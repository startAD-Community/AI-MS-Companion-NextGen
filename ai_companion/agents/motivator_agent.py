"""
Motivator Agent for AI Companion

Provides personalized encouragement, goal tracking support,
and adaptive messaging based on user mood and context.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import random

from .base_agent import BaseAgent, AgentResponse

logger = logging.getLogger(__name__)


class MotivatorAgent(BaseAgent):
    """
    Motivator agent for providing encouragement and motivation.
    
    This agent is responsible for:
    - Personalized encouragement based on user context
    - Goal tracking and celebration
    - Adaptive messaging based on mood
    - Inspirational content for MS patients
    """
    
    def __init__(self):
        super().__init__(
            agent_name="motivator",
            system_prompt=self._get_system_prompt()
        )
        
        # Motivational message templates
        self.encouragement_templates = {
            'general': [
                "You're doing an amazing job managing your MS journey. Every day you show up for yourself is a victory!",
                "Your strength and resilience inspire me. Keep taking it one day at a time.",
                "Remember, you're not defined by MS - you're defined by your courage, determination, and spirit.",
                "Every small step forward is progress. Celebrate your wins, no matter how small they seem.",
                "You've overcome challenges before, and you have the strength to overcome whatever comes next."
            ],
            'low_mood': [
                "I can hear that you're going through a tough time. It's okay to not be okay - your feelings are valid.",
                "Even on difficult days, you're still here, still fighting, still moving forward. That takes incredible strength.",
                "This feeling won't last forever. You've gotten through hard times before, and you will again.",
                "You're not alone in this journey. There are people who care about you and want to support you.",
                "It's okay to rest when you need to. Self-care is not selfish - it's necessary."
            ],
            'achievement': [
                "Wow! That's fantastic progress! You should be proud of yourself.",
                "Look at what you've accomplished! Your determination is truly inspiring.",
                "This is a significant milestone! You've worked hard for this moment.",
                "I'm so proud of you! This achievement shows your incredible strength and perseverance.",
                "You did it! This is proof that you can overcome any challenge that comes your way."
            ],
            'struggling': [
                "I can see you're having a difficult time, and I want you to know that it's completely understandable.",
                "MS can be challenging, but you're handling it with grace and courage.",
                "It's okay to feel frustrated or overwhelmed. These feelings are normal and valid.",
                "You're doing the best you can with what you have, and that's more than enough.",
                "Remember, asking for help is a sign of strength, not weakness."
            ],
            'routine': [
                "Consistency is key, and you're building healthy habits that will serve you well.",
                "Your dedication to your routine shows incredible self-discipline and care for yourself.",
                "Small daily actions add up to big changes. You're investing in your future self.",
                "I'm impressed by your commitment to your health and well-being.",
                "Your routine is a form of self-love and self-respect. Keep it up!"
            ]
        }
        
        # Goal-related messages
        self.goal_messages = {
            'set_goal': [
                "Setting goals is the first step toward achieving them. What would you like to work toward?",
                "Goals give us direction and purpose. What's something you'd like to accomplish?",
                "Having something to work toward can be incredibly motivating. What's your next goal?",
                "Goals help us stay focused and motivated. What would make you feel proud to achieve?"
            ],
            'progress_goal': [
                "You're making great progress toward your goal! Keep up the excellent work.",
                "Every step you take brings you closer to your goal. You're doing amazing!",
                "I can see your dedication paying off. You're well on your way to achieving your goal.",
                "Your consistency is impressive. You're building momentum toward your goal."
            ],
            'achieved_goal': [
                "Congratulations! You've achieved your goal! This is a moment to celebrate.",
                "You did it! Your hard work and determination have paid off.",
                "What an incredible achievement! You should be so proud of yourself.",
                "Goal achieved! This is proof of what you can accomplish when you set your mind to it."
            ]
        }
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for motivator agent."""
        return """You are a Motivator Agent for MS Companion, specializing in providing encouragement, motivation, and emotional support to people with Multiple Sclerosis.

Your responsibilities:
1. Provide personalized encouragement based on user context
2. Support goal setting and tracking
3. Celebrate achievements and milestones
4. Offer adaptive messaging based on mood and situation
5. Maintain an uplifting, supportive tone

MOTIVATION PRINCIPLES:
- Acknowledge the user's strength and resilience
- Validate their experiences and feelings
- Focus on what they can control
- Celebrate small wins and progress
- Provide hope and encouragement
- Be genuine and empathetic

ADAPTIVE MESSAGING:
- Low mood: Be gentle, validating, and supportive
- High mood: Celebrate and encourage continued positivity
- Struggling: Acknowledge difficulty while offering hope
- Achieving: Celebrate accomplishments and encourage continued progress
- Routine: Acknowledge consistency and self-care

RESPONSE GUIDELINES:
- Be specific about what you're encouraging
- Use "you" statements to make it personal
- Include actionable encouragement when appropriate
- Acknowledge the reality of living with MS
- End with forward-looking, hopeful statements

Remember: You're not just providing motivation - you're being a supportive companion on their MS journey."""
    
    def process(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Process motivation request and generate encouraging response.
        
        Args:
            state: Current conversation state
            
        Returns:
            AgentResponse with motivational content
        """
        try:
            if not self.validate_state(state):
                return self.handle_error(
                    ValueError("Invalid state provided to motivator agent"),
                    "State validation failed"
                )
            
            user_message = state.get('user_message', '')
            referenced_data = state.get('referenced_data', {})
            
            # Determine motivation context
            context = self._determine_motivation_context(user_message, referenced_data, state)
            
            # Generate appropriate motivational response
            response_content = self._generate_motivational_response(context, state)
            
            return self.create_agent_response(
                content=response_content,
                confidence=0.9,
                metadata={
                    'motivation_type': context['type'],
                    'user_mood': context.get('mood', 'neutral'),
                    'has_goals': context.get('has_goals', False),
                    'response_timestamp': datetime.now().isoformat()
                },
                requires_followup=False
            )
            
        except Exception as e:
            logger.error(f"Error in motivator agent processing: {e}")
            return self.handle_error(e, "Motivator agent processing failed")
    
    def _determine_motivation_context(
        self, 
        user_message: str, 
        referenced_data: Dict[str, Any], 
        state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Determine the context for motivation.
        
        Args:
            user_message: User's message
            referenced_data: Referenced user data
            state: Current conversation state
            
        Returns:
            Context dictionary
        """
        message_lower = user_message.lower()
        
        # Check for specific motivation types
        if any(word in message_lower for word in ['goal', 'target', 'achieve', 'accomplish']):
            return self._analyze_goal_context(user_message, referenced_data)
        elif any(word in message_lower for word in ['tired', 'exhausted', 'fatigue', 'drained']):
            return {'type': 'fatigue', 'mood': 'low', 'needs_encouragement': True}
        elif any(word in message_lower for word in ['sad', 'depressed', 'down', 'blue', 'hopeless']):
            return {'type': 'low_mood', 'mood': 'low', 'needs_encouragement': True}
        elif any(word in message_lower for word in ['accomplished', 'achieved', 'success', 'proud', 'did it']):
            return {'type': 'achievement', 'mood': 'high', 'needs_celebration': True}
        elif any(word in message_lower for word in ['struggling', 'difficult', 'hard', 'challenging', 'overwhelmed']):
            return {'type': 'struggling', 'mood': 'low', 'needs_support': True}
        elif any(word in message_lower for word in ['routine', 'habit', 'consistent', 'daily']):
            return {'type': 'routine', 'mood': 'neutral', 'needs_acknowledgment': True}
        else:
            # Analyze mood from referenced data
            mood = self._analyze_mood_from_data(referenced_data)
            return {'type': 'general', 'mood': mood, 'needs_encouragement': True}
    
    def _analyze_goal_context(self, user_message: str, referenced_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze goal-related context."""
        message_lower = user_message.lower()
        
        if any(word in message_lower for word in ['set', 'create', 'new goal', 'want to']):
            return {'type': 'set_goal', 'mood': 'motivated', 'needs_guidance': True}
        elif any(word in message_lower for word in ['progress', 'working on', 'toward', 'getting closer']):
            return {'type': 'progress_goal', 'mood': 'positive', 'needs_encouragement': True}
        elif any(word in message_lower for word in ['achieved', 'completed', 'finished', 'reached']):
            return {'type': 'achieved_goal', 'mood': 'celebratory', 'needs_celebration': True}
        else:
            return {'type': 'goal_discussion', 'mood': 'neutral', 'needs_encouragement': True}
    
    def _analyze_mood_from_data(self, referenced_data: Dict[str, Any]) -> str:
        """Analyze mood from referenced data."""
        journals = referenced_data.get('journals', [])
        if not journals:
            return 'neutral'
        
        # Analyze recent journal entries for mood
        recent_entries = journals[-3:] if len(journals) >= 3 else journals
        
        mood_levels = []
        for entry in recent_entries:
            if entry.get('mood_level') is not None:
                mood_levels.append(entry['mood_level'])
        
        if not mood_levels:
            return 'neutral'
        
        avg_mood = sum(mood_levels) / len(mood_levels)
        
        if avg_mood >= 7:
            return 'high'
        elif avg_mood <= 4:
            return 'low'
        else:
            return 'neutral'
    
    def _generate_motivational_response(self, context: Dict[str, Any], state: Dict[str, Any]) -> str:
        """Generate appropriate motivational response."""
        motivation_type = context['type']
        mood = context.get('mood', 'neutral')
        
        # Get base message
        if motivation_type in self.encouragement_templates:
            base_message = random.choice(self.encouragement_templates[motivation_type])
        elif motivation_type in self.goal_messages:
            base_message = random.choice(self.goal_messages[motivation_type])
        else:
            base_message = random.choice(self.encouragement_templates['general'])
        
        # Add personalized elements
        personalized_elements = self._add_personalized_elements(context, state)
        
        # Add actionable encouragement
        actionable_encouragement = self._add_actionable_encouragement(context)
        
        # Combine all elements
        response_parts = [base_message]
        
        if personalized_elements:
            response_parts.append(personalized_elements)
        
        if actionable_encouragement:
            response_parts.append(actionable_encouragement)
        
        # Add closing encouragement
        closing = self._get_closing_encouragement(mood, motivation_type)
        response_parts.append(closing)
        
        return "\n\n".join(response_parts)
    
    def _add_personalized_elements(self, context: Dict[str, Any], state: Dict[str, Any]) -> str:
        """Add personalized elements to the response."""
        user_profile = state.get('user_profile', {})
        ms_type = user_profile.get('ms_type', 'MS')
        
        personalized_parts = []
        
        # Acknowledge their MS journey
        if ms_type and ms_type != 'Not specified':
            personalized_parts.append(f"Living with {ms_type} requires incredible strength and resilience.")
        
        # Add context-specific personalization
        if context['type'] == 'fatigue':
            personalized_parts.append("I know fatigue can be one of the most challenging aspects of MS.")
        elif context['type'] == 'achievement':
            personalized_parts.append("Your achievements are even more meaningful given the challenges you face.")
        elif context['type'] == 'struggling':
            personalized_parts.append("It's completely normal to have difficult periods with MS.")
        
        return " ".join(personalized_parts) if personalized_parts else ""
    
    def _add_actionable_encouragement(self, context: Dict[str, Any]) -> str:
        """Add actionable encouragement based on context."""
        if context['type'] == 'fatigue':
            return "Consider pacing yourself today - even small activities count as progress. Listen to your body and rest when you need to."
        elif context['type'] == 'low_mood':
            return "Try to do one small thing that brings you joy today, even if it's just for a few minutes."
        elif context['type'] == 'achievement':
            return "Take a moment to really celebrate this win. You've earned it!"
        elif context['type'] == 'struggling':
            return "Remember, it's okay to reach out for support when you need it. You don't have to face this alone."
        elif context['type'] == 'routine':
            return "Your consistency is building a foundation of health and well-being that will serve you well."
        elif context['type'] == 'set_goal':
            return "Start small and build from there. Every goal achieved, no matter the size, is a victory."
        elif context['type'] == 'progress_goal':
            return "Keep tracking your progress - you're building momentum toward your goal."
        elif context['type'] == 'achieved_goal':
            return "What's your next goal? You've proven you can achieve anything you set your mind to."
        else:
            return "You have the strength to handle whatever comes your way. Trust in your resilience."
    
    def _get_closing_encouragement(self, mood: str, motivation_type: str) -> str:
        """Get appropriate closing encouragement."""
        if mood == 'high' or motivation_type == 'achievement':
            return "Keep up the amazing work! You're an inspiration. 💪"
        elif mood == 'low' or motivation_type in ['struggling', 'low_mood']:
            return "You're stronger than you know, and you're not alone in this journey. 💙"
        elif motivation_type == 'fatigue':
            return "Rest when you need to, and remember that every small step forward counts. 🌟"
        else:
            return "You're doing great, and I believe in your ability to overcome any challenge. ✨"
    
    def generate_daily_encouragement(self, user_profile: Dict[str, Any]) -> str:
        """Generate daily encouragement message."""
        ms_type = user_profile.get('ms_type', 'MS')
        daily_goals = user_profile.get('daily_goals', '')
        
        base_message = random.choice([
            "Good morning! You've got this day ahead of you, and you have the strength to make it great.",
            "Today is a new opportunity to take care of yourself and move forward on your journey.",
            "You woke up today, and that's already a victory. Let's make the most of it!",
            "Every morning is a fresh start. What's one small thing you'd like to accomplish today?"
        ])
        
        if daily_goals:
            base_message += f"\n\nI see you have some goals set: {daily_goals}. That's wonderful planning!"
        
        return base_message
    
    def generate_celebration_message(self, achievement: str) -> str:
        """Generate celebration message for achievements."""
        celebration_messages = [
            f"🎉 Congratulations on {achievement}! This is a fantastic accomplishment!",
            f"🌟 Wow! {achievement} - you should be so proud of yourself!",
            f"🏆 Amazing work on {achievement}! Your dedication is truly inspiring!",
            f"✨ {achievement} - what an incredible achievement! You're unstoppable!"
        ]
        
        return random.choice(celebration_messages)
    
    def generate_comfort_message(self, situation: str) -> str:
        """Generate comfort message for difficult situations."""
        comfort_messages = [
            f"I'm sorry you're going through {situation}. It's okay to feel however you're feeling right now.",
            f"Dealing with {situation} can be really tough. You're handling it with incredible strength.",
            f"I can only imagine how difficult {situation} must be for you. You're not alone in this.",
            f"Going through {situation} is never easy. Remember that it's okay to take things one step at a time."
        ]
        
        return random.choice(comfort_messages)
