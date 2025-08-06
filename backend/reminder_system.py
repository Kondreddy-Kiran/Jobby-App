import threading
import time
import schedule
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Optional
import json

logger = logging.getLogger(__name__)

class ReminderSystem:
    def __init__(self, mongo_db, voice_processor, twilio_client):
        self.mongo_db = mongo_db
        self.voice_processor = voice_processor
        self.twilio_client = twilio_client
        self.active_reminders = {}
        self.scheduler_thread = None
        self.is_running = False
        
        # Reminder types and their default configurations
        self.reminder_types = {
            'medication': {
                'default_frequency': 'daily',
                'notification_methods': ['voice', 'sms'],
                'snooze_duration': 15,  # minutes
                'max_attempts': 3
            },
            'appointment': {
                'default_frequency': 'once',
                'notification_methods': ['voice', 'sms'],
                'advance_notice': [24, 2],  # hours before
                'snooze_duration': 30,
                'max_attempts': 2
            },
            'check_in': {
                'default_frequency': 'daily',
                'notification_methods': ['voice'],
                'preferred_times': ['09:00', '18:00'],
                'snooze_duration': 60,
                'max_attempts': 2
            },
            'meal': {
                'default_frequency': 'daily',
                'notification_methods': ['voice'],
                'default_times': ['08:00', '12:00', '18:00'],
                'snooze_duration': 30,
                'max_attempts': 1
            },
            'exercise': {
                'default_frequency': 'daily',
                'notification_methods': ['voice'],
                'preferred_times': ['10:00', '16:00'],
                'snooze_duration': 60,
                'max_attempts': 1
            }
        }
    
    def start_scheduler(self):
        """Start the reminder scheduler in a background thread"""
        if self.is_running:
            return
        
        self.is_running = True
        self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.scheduler_thread.start()
        logger.info("Reminder scheduler started")
    
    def stop_scheduler(self):
        """Stop the reminder scheduler"""
        self.is_running = False
        if self.scheduler_thread:
            self.scheduler_thread.join()
        logger.info("Reminder scheduler stopped")
    
    def _run_scheduler(self):
        """Run the scheduler loop"""
        while self.is_running:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    def create_reminder(self, user_id: str, reminder_data: Dict) -> str:
        """Create a new reminder"""
        try:
            reminder = {
                'user_id': user_id,
                'type': reminder_data.get('type', 'medication'),
                'title': reminder_data.get('title', ''),
                'description': reminder_data.get('description', ''),
                'frequency': reminder_data.get('frequency', 'daily'),
                'time': reminder_data.get('time', '09:00'),
                'days': reminder_data.get('days', ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']),
                'start_date': reminder_data.get('start_date', datetime.now().date()),
                'end_date': reminder_data.get('end_date'),
                'notification_methods': reminder_data.get('notification_methods', ['voice']),
                'is_active': True,
                'created_at': datetime.utcnow(),
                'attempts': 0,
                'last_triggered': None,
                'last_acknowledged': None,
                'snooze_count': 0
            }
            
            # Insert into database
            result = self.mongo_db.reminders.insert_one(reminder)
            reminder_id = str(result.inserted_id)
            
            # Schedule the reminder
            self._schedule_reminder(reminder_id, reminder)
            
            logger.info(f"Created reminder {reminder_id} for user {user_id}")
            return reminder_id
            
        except Exception as e:
            logger.error(f"Error creating reminder: {e}")
            return None
    
    def _schedule_reminder(self, reminder_id: str, reminder: Dict):
        """Schedule a reminder with the scheduler"""
        try:
            reminder_time = reminder['time']
            frequency = reminder['frequency']
            days = reminder.get('days', [])
            
            if frequency == 'daily':
                if days:
                    for day in days:
                        getattr(schedule.every(), day.lower()).at(reminder_time).do(
                            self._trigger_reminder, reminder_id
                        )
                else:
                    schedule.every().day.at(reminder_time).do(
                        self._trigger_reminder, reminder_id
                    )
            elif frequency == 'weekly':
                schedule.every().week.at(reminder_time).do(
                    self._trigger_reminder, reminder_id
                )
            elif frequency == 'once':
                # For one-time reminders, calculate exact datetime
                schedule_time = datetime.strptime(
                    f"{reminder['start_date']} {reminder_time}", 
                    "%Y-%m-%d %H:%M"
                )
                if schedule_time > datetime.now():
                    schedule.every().day.at(reminder_time).do(
                        self._trigger_reminder, reminder_id
                    ).tag(f"once_{reminder_id}")
            
            self.active_reminders[reminder_id] = reminder
            
        except Exception as e:
            logger.error(f"Error scheduling reminder {reminder_id}: {e}")
    
    def _trigger_reminder(self, reminder_id: str):
        """Trigger a reminder notification"""
        try:
            # Get fresh reminder data from database
            reminder = self.mongo_db.reminders.find_one({"_id": reminder_id})
            if not reminder or not reminder.get('is_active'):
                return
            
            user = self.mongo_db.users.find_one({"user_id": reminder['user_id']})
            if not user:
                logger.warning(f"User not found for reminder {reminder_id}")
                return
            
            # Check if reminder should still be active
            if reminder.get('end_date') and datetime.now().date() > reminder['end_date']:
                self._deactivate_reminder(reminder_id)
                return
            
            # Update attempt count
            attempts = reminder.get('attempts', 0) + 1
            self.mongo_db.reminders.update_one(
                {"_id": reminder_id},
                {
                    "$set": {
                        "attempts": attempts,
                        "last_triggered": datetime.utcnow()
                    }
                }
            )
            
            # Send notifications
            notification_methods = reminder.get('notification_methods', ['voice'])
            
            if 'voice' in notification_methods:
                self._send_voice_notification(user, reminder)
            
            if 'sms' in notification_methods and user.get('phone'):
                self._send_sms_notification(user, reminder)
            
            # Log the reminder
            self._log_reminder_event(reminder_id, 'triggered', {
                'attempt': attempts,
                'methods': notification_methods
            })
            
            # Schedule retry if not acknowledged
            max_attempts = self.reminder_types.get(
                reminder['type'], {}
            ).get('max_attempts', 3)
            
            if attempts < max_attempts:
                snooze_duration = self.reminder_types.get(
                    reminder['type'], {}
                ).get('snooze_duration', 15)
                
                # Schedule retry
                retry_time = datetime.now() + timedelta(minutes=snooze_duration)
                schedule.every().day.at(retry_time.strftime("%H:%M")).do(
                    self._trigger_reminder, reminder_id
                ).tag(f"retry_{reminder_id}_{attempts}")
            
        except Exception as e:
            logger.error(f"Error triggering reminder {reminder_id}: {e}")
    
    def _send_voice_notification(self, user: Dict, reminder: Dict):
        """Send voice notification for reminder"""
        try:
            name = user.get('name', 'there')
            reminder_type = reminder['type']
            title = reminder['title']
            description = reminder.get('description', '')
            
            # Create personalized voice message
            messages = {
                'medication': f"Hello {name}, it's time for your medication: {title}. {description}",
                'appointment': f"Hello {name}, you have an appointment reminder: {title}. {description}",
                'check_in': f"Hello {name}, this is your daily check-in. How are you feeling today?",
                'meal': f"Hello {name}, it's time for your meal: {title}.",
                'exercise': f"Hello {name}, it's time for your exercise: {title}. {description}"
            }
            
            message = messages.get(reminder_type, f"Hello {name}, reminder: {title}")
            
            # If user has phone, make a call
            if user.get('phone') and self.twilio_client:
                self._make_reminder_call(user['phone'], message)
            
            # Also log for web interface
            logger.info(f"Voice reminder sent to {user['user_id']}: {message}")
            
        except Exception as e:
            logger.error(f"Error sending voice notification: {e}")
    
    def _make_reminder_call(self, phone_number: str, message: str):
        """Make a phone call for reminder"""
        try:
            call = self.twilio_client.calls.create(
                twiml=f'<Response><Say voice="alice">{message}</Say><Gather input="speech dtmf" action="/api/twilio/reminder-response" method="POST"><Say>Press 1 or say yes to confirm you received this reminder.</Say></Gather></Response>',
                to=phone_number,
                from_="+1234567890"  # Your Twilio number
            )
            logger.info(f"Reminder call initiated: {call.sid}")
        except Exception as e:
            logger.error(f"Error making reminder call: {e}")
    
    def _send_sms_notification(self, user: Dict, reminder: Dict):
        """Send SMS notification for reminder"""
        try:
            name = user.get('name', 'there')
            title = reminder['title']
            reminder_type = reminder['type']
            
            message = f"EchoCare Reminder: {title} ({reminder_type}). Reply 'OK' to confirm."
            
            if self.twilio_client and user.get('phone'):
                sms = self.twilio_client.messages.create(
                    body=message,
                    from_="+1234567890",  # Your Twilio number
                    to=user['phone']
                )
                logger.info(f"SMS reminder sent: {sms.sid}")
        except Exception as e:
            logger.error(f"Error sending SMS notification: {e}")
    
    def acknowledge_reminder(self, reminder_id: str, user_id: str, method: str = 'voice'):
        """Acknowledge that a reminder was received"""
        try:
            # Update reminder status
            self.mongo_db.reminders.update_one(
                {"_id": reminder_id, "user_id": user_id},
                {
                    "$set": {
                        "last_acknowledged": datetime.utcnow(),
                        "snooze_count": 0
                    }
                }
            )
            
            # Cancel any pending retries
            schedule.clear(f"retry_{reminder_id}")
            
            # Log acknowledgment
            self._log_reminder_event(reminder_id, 'acknowledged', {
                'method': method,
                'timestamp': datetime.utcnow()
            })
            
            logger.info(f"Reminder {reminder_id} acknowledged by user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error acknowledging reminder: {e}")
            return False
    
    def snooze_reminder(self, reminder_id: str, user_id: str, minutes: int = None):
        """Snooze a reminder for a specified duration"""
        try:
            reminder = self.mongo_db.reminders.find_one({"_id": reminder_id, "user_id": user_id})
            if not reminder:
                return False
            
            # Use default snooze duration if not specified
            if minutes is None:
                minutes = self.reminder_types.get(
                    reminder['type'], {}
                ).get('snooze_duration', 15)
            
            # Update snooze count
            snooze_count = reminder.get('snooze_count', 0) + 1
            self.mongo_db.reminders.update_one(
                {"_id": reminder_id},
                {"$set": {"snooze_count": snooze_count}}
            )
            
            # Schedule snoozed reminder
            snooze_time = datetime.now() + timedelta(minutes=minutes)
            schedule.every().day.at(snooze_time.strftime("%H:%M")).do(
                self._trigger_reminder, reminder_id
            ).tag(f"snooze_{reminder_id}_{snooze_count}")
            
            # Log snooze
            self._log_reminder_event(reminder_id, 'snoozed', {
                'duration_minutes': minutes,
                'snooze_count': snooze_count
            })
            
            logger.info(f"Reminder {reminder_id} snoozed for {minutes} minutes")
            return True
            
        except Exception as e:
            logger.error(f"Error snoozing reminder: {e}")
            return False
    
    def get_user_reminders(self, user_id: str, active_only: bool = True) -> List[Dict]:
        """Get all reminders for a user"""
        try:
            query = {"user_id": user_id}
            if active_only:
                query["is_active"] = True
            
            reminders = list(self.mongo_db.reminders.find(query, {"_id": 0}))
            return reminders
            
        except Exception as e:
            logger.error(f"Error getting user reminders: {e}")
            return []
    
    def update_reminder(self, reminder_id: str, user_id: str, updates: Dict) -> bool:
        """Update an existing reminder"""
        try:
            # Remove the old schedule
            schedule.clear(f"reminder_{reminder_id}")
            
            # Update in database
            result = self.mongo_db.reminders.update_one(
                {"_id": reminder_id, "user_id": user_id},
                {"$set": updates}
            )
            
            if result.modified_count > 0:
                # Get updated reminder and reschedule
                reminder = self.mongo_db.reminders.find_one({"_id": reminder_id})
                self._schedule_reminder(reminder_id, reminder)
                
                logger.info(f"Reminder {reminder_id} updated successfully")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error updating reminder: {e}")
            return False
    
    def delete_reminder(self, reminder_id: str, user_id: str) -> bool:
        """Delete a reminder"""
        try:
            # Remove from scheduler
            schedule.clear(f"reminder_{reminder_id}")
            schedule.clear(f"retry_{reminder_id}")
            schedule.clear(f"snooze_{reminder_id}")
            
            # Deactivate in database (soft delete)
            result = self.mongo_db.reminders.update_one(
                {"_id": reminder_id, "user_id": user_id},
                {"$set": {"is_active": False, "deleted_at": datetime.utcnow()}}
            )
            
            # Remove from active reminders
            if reminder_id in self.active_reminders:
                del self.active_reminders[reminder_id]
            
            logger.info(f"Reminder {reminder_id} deleted")
            return result.modified_count > 0
            
        except Exception as e:
            logger.error(f"Error deleting reminder: {e}")
            return False
    
    def _deactivate_reminder(self, reminder_id: str):
        """Deactivate a reminder (e.g., when end date is reached)"""
        try:
            self.mongo_db.reminders.update_one(
                {"_id": reminder_id},
                {"$set": {"is_active": False}}
            )
            
            # Remove from scheduler
            schedule.clear(f"reminder_{reminder_id}")
            
            if reminder_id in self.active_reminders:
                del self.active_reminders[reminder_id]
                
        except Exception as e:
            logger.error(f"Error deactivating reminder: {e}")
    
    def _log_reminder_event(self, reminder_id: str, event_type: str, details: Dict):
        """Log reminder events for tracking"""
        try:
            log_entry = {
                'reminder_id': reminder_id,
                'event_type': event_type,
                'timestamp': datetime.utcnow(),
                'details': details
            }
            
            self.mongo_db.reminder_logs.insert_one(log_entry)
            
        except Exception as e:
            logger.error(f"Error logging reminder event: {e}")
    
    def get_reminder_statistics(self, user_id: str, days: int = 30) -> Dict:
        """Get reminder statistics for a user"""
        try:
            start_date = datetime.utcnow() - timedelta(days=days)
            
            # Get reminder logs
            logs = list(self.mongo_db.reminder_logs.find({
                "timestamp": {"$gte": start_date}
            }))
            
            # Calculate statistics
            stats = {
                'total_reminders': 0,
                'acknowledged': 0,
                'snoozed': 0,
                'missed': 0,
                'acknowledgment_rate': 0,
                'most_frequent_type': '',
                'avg_response_time': 0
            }
            
            # Analyze logs
            reminder_counts = {}
            for log in logs:
                event_type = log['event_type']
                if event_type == 'triggered':
                    stats['total_reminders'] += 1
                elif event_type == 'acknowledged':
                    stats['acknowledged'] += 1
                elif event_type == 'snoozed':
                    stats['snoozed'] += 1
            
            # Calculate rates
            if stats['total_reminders'] > 0:
                stats['acknowledgment_rate'] = (stats['acknowledged'] / stats['total_reminders']) * 100
                stats['missed'] = stats['total_reminders'] - stats['acknowledged']
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting reminder statistics: {e}")
            return {}
    
    def create_default_reminders(self, user_id: str, user_profile: Dict):
        """Create default reminders based on user profile"""
        try:
            default_reminders = []
            
            # Daily check-in
            default_reminders.append({
                'type': 'check_in',
                'title': 'Daily Wellness Check',
                'description': 'How are you feeling today?',
                'frequency': 'daily',
                'time': '09:00',
                'notification_methods': ['voice']
            })
            
            # Medication reminders if user has medications
            if user_profile.get('medications'):
                for medication in user_profile['medications']:
                    default_reminders.append({
                        'type': 'medication',
                        'title': f"Take {medication.get('name', 'medication')}",
                        'description': f"Dosage: {medication.get('dosage', 'as prescribed')}",
                        'frequency': 'daily',
                        'time': medication.get('time', '08:00'),
                        'notification_methods': ['voice', 'sms']
                    })
            
            # Create the reminders
            created_reminders = []
            for reminder_data in default_reminders:
                reminder_id = self.create_reminder(user_id, reminder_data)
                if reminder_id:
                    created_reminders.append(reminder_id)
            
            logger.info(f"Created {len(created_reminders)} default reminders for user {user_id}")
            return created_reminders
            
        except Exception as e:
            logger.error(f"Error creating default reminders: {e}")
            return []