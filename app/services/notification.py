from typing import List, Optional
from uuid import UUID
import firebase_admin
from firebase_admin import credentials, messaging
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.notification_token import NotificationToken
from app.models.alert import Alert
from app.config import settings
import os


class NotificationService:
    """
    Service for sending push notifications via Firebase Cloud Messaging.
    """
    
    _firebase_initialized = False
    
    def __init__(self, db: Session):
        self.db = db
        self._initialize_firebase()
    
    @classmethod
    def _initialize_firebase(cls):
        """
        Initialize Firebase Admin SDK.
        Only initializes once per application lifecycle.
        """
        if cls._firebase_initialized:
            return
        
        try:
            # Check if credentials file exists
            if os.path.exists(settings.FIREBASE_CREDENTIALS_PATH):
                cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
                firebase_admin.initialize_app(cred)
                cls._firebase_initialized = True
                print("Firebase initialized successfully!")
            else:
                print(f"Warning: Firebase credentials file not found at {settings.FIREBASE_CREDENTIALS_PATH}")
        except Exception as e:
            print(f"Error initializing Firebase: {e}")
    
    def register_token(self, user_id: UUID, token: str, device_type: str = "android") -> NotificationToken:
        """
        Register a new FCM token for a user.
        
        Args:
            user_id: UUID of the user
            token: FCM token string
            device_type: Type of device ('android' or 'ios')
            
        Returns:
            NotificationToken object
        """
        # Check if token already exists
        existing_token = self.db.query(NotificationToken).filter(
            NotificationToken.token == token
        ).first()
        
        if existing_token:
            # Update existing token
            existing_token.user_id = user_id
            existing_token.device_type = device_type
            self.db.commit()
            self.db.refresh(existing_token)
            return existing_token
        
        # Create new token
        notification_token = NotificationToken(
            user_id=user_id,
            token=token,
            device_type=device_type
        )
        
        self.db.add(notification_token)
        self.db.commit()
        self.db.refresh(notification_token)
        
        return notification_token
    
    def get_user_tokens(self, user_id: UUID) -> List[str]:
        """
        Get all active FCM tokens for a user.
        
        Args:
            user_id: UUID of the user
            
        Returns:
            List of FCM token strings
        """
        tokens = self.db.query(NotificationToken).filter(
            NotificationToken.user_id == user_id
        ).all()
        
        return [token.token for token in tokens]
    
    def send_alert_notification(self, alert: Alert) -> Optional[messaging.BatchResponse]:
        """
        Send push notification for an alert.
        
        Args:
            alert: Alert object
            
        Returns:
            Firebase BatchResponse or None if failed
        """
        if not self._firebase_initialized:
            print("Firebase not initialized, skipping notification")
            return None
        
        # Get the child's parent user
        from app.models.child import Child
        child = self.db.query(Child).filter(Child.id == alert.child_id).first()
        
        if not child:
            print(f"Child not found for alert {alert.id}")
            return None
        
        # Get parent's FCM tokens
        tokens = self.get_user_tokens(child.user_id)
        
        if not tokens:
            print(f"No FCM tokens found for user {child.user_id}")
            return None
        
        # Create notification message
        notification = messaging.Notification(
            title=alert.title,
            body=alert.message
        )
        
        # Create data payload for the app to handle
        data = {
            'alert_id': str(alert.id),
            'child_id': str(alert.child_id),
            'alert_type': alert.alert_type.value,
            'created_at': alert.created_at.isoformat(),
            'click_action': 'FLUTTER_NOTIFICATION_CLICK'
        }
        
        # Create message for each token
        messages = []
        for token in tokens:
            message = messaging.Message(
                notification=notification,
                data=data,
                token=token,
                android=messaging.AndroidConfig(
                    priority='high',
                    notification=messaging.AndroidNotification(
                        sound='default',
                        priority='high'
                    )
                ),
                apns=messaging.APNSConfig(
                    payload=messaging.APNSPayload(
                        aps=messaging.Aps(
                            sound='default',
                            badge=1
                        )
                    )
                )
            )
            messages.append(message)
        
        try:
            # Send batch notification
            response = messaging.send_all(messages)
            print(f"Successfully sent {response.success_count} notifications")
            
            # Handle failed tokens
            if response.failure_count > 0:
                self._handle_failed_tokens(tokens, response)
            
            return response
        except Exception as e:
            print(f"Error sending notification: {e}")
            return None
    
    def _handle_failed_tokens(self, tokens: List[str], response: messaging.BatchResponse):
        """
        Remove invalid tokens from database.
        
        Args:
            tokens: List of tokens that were attempted
            response: Firebase BatchResponse
        """
        for idx, result in enumerate(response.responses):
            if not result.success:
                # Check if token is invalid
                if result.exception:
                    error_code = result.exception.code if hasattr(result.exception, 'code') else None
                    
                    if error_code in ['NOT_FOUND', 'INVALID_ARGUMENT', 'UNREGISTERED']:
                        # Remove invalid token
                        token_to_remove = tokens[idx]
                        self.db.query(NotificationToken).filter(
                            NotificationToken.token == token_to_remove
                        ).delete()
                        
                        print(f"Removed invalid token: {token_to_remove[:20]}...")
        
        self.db.commit()
    
    def send_custom_notification(
        self,
        user_id: UUID,
        title: str,
        message: str,
        data: Optional[dict] = None
    ) -> Optional[messaging.BatchResponse]:
        """
        Send a custom notification to a user.
        
        Args:
            user_id: UUID of the user
            title: Notification title
            message: Notification message
            data: Optional data payload
            
        Returns:
            Firebase BatchResponse or None if failed
        """
        if not self._firebase_initialized:
            print("Firebase not initialized, skipping notification")
            return None
        
        tokens = self.get_user_tokens(user_id)
        
        if not tokens:
            print(f"No FCM tokens found for user {user_id}")
            return None
        
        notification = messaging.Notification(title=title, body=message)
        
        messages = [
            messaging.Message(
                notification=notification,
                data=data or {},
                token=token
            )
            for token in tokens
        ]
        
        try:
            response = messaging.send_all(messages)
            return response
        except Exception as e:
            print(f"Error sending custom notification: {e}")
            return None
