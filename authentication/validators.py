"""
Custom validators for authentication and security.
"""

import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _


class ComplexPasswordValidator:
    """
    Custom password validator for enhanced security.
    Ensures passwords meet MS Companion security requirements.
    """
    
    def __init__(self, min_length=12):
        self.min_length = min_length
    
    def validate(self, password, user=None):
        if len(password) < self.min_length:
            raise ValidationError(
                _("Password must be at least %(min_length)d characters long."),
                code='password_too_short',
                params={'min_length': self.min_length},
            )
        
        # Check for at least one uppercase letter
        if not re.search(r'[A-Z]', password):
            raise ValidationError(
                _("Password must contain at least one uppercase letter."),
                code='password_no_upper',
            )
        
        # Check for at least one lowercase letter
        if not re.search(r'[a-z]', password):
            raise ValidationError(
                _("Password must contain at least one lowercase letter."),
                code='password_no_lower',
            )
        
        # Check for at least one digit
        if not re.search(r'\d', password):
            raise ValidationError(
                _("Password must contain at least one digit."),
                code='password_no_digit',
            )
        
        # Check for at least one special character
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            raise ValidationError(
                _("Password must contain at least one special character."),
                code='password_no_special',
            )
        
        # Check for common patterns
        if re.search(r'(.)\1{2,}', password):
            raise ValidationError(
                _("Password cannot contain more than 2 consecutive identical characters."),
                code='password_repeated_chars',
            )
        
        # Check for common sequences
        common_sequences = [
            '123', 'abc', 'qwe', 'asd', 'zxc',
            'password', 'admin', 'user', 'login'
        ]
        password_lower = password.lower()
        for sequence in common_sequences:
            if sequence in password_lower:
                raise ValidationError(
                    _("Password cannot contain common sequences like '%(sequence)s'."),
                    code='password_common_sequence',
                    params={'sequence': sequence},
                )
    
    def get_help_text(self):
        return _(
            "Password must be at least %(min_length)d characters long, "
            "contain at least one uppercase letter, one lowercase letter, "
            "one digit, and one special character. "
            "Cannot contain common sequences or repeated characters."
        ) % {'min_length': self.min_length}



