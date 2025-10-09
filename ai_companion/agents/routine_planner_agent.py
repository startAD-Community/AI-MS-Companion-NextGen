"""
Routine Planner Agent for AI Companion

Provides daily routine suggestions, health tips, and lifestyle recommendations
tailored for people with MS.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import random

from .base_agent import BaseAgent, AgentResponse

logger = logging.getLogger(__name__)


class RoutinePlannerAgent(BaseAgent):
    """
    Routine planner agent for daily suggestions and health tips.
    
    This agent is responsible for:
    - Daily routine suggestions
    - Exercise recommendations
    - Sleep hygiene tips
    - Stress management strategies
    - Meal planning suggestions
    - Activity pacing advice
    """
    
    def __init__(self):
        super().__init__(
            agent_name="routine_planner",
            system_prompt=self._get_system_prompt()
        )
        
        # Routine templates
        self.routine_templates = {
            'morning': [
                "Start your day with gentle stretching or yoga to wake up your body",
                "Take a few minutes for deep breathing or meditation",
                "Have a nutritious breakfast with protein and fiber",
                "Review your day and set realistic goals",
                "Take any morning medications with food"
            ],
            'midday': [
                "Take a short break to rest your eyes and stretch",
                "Have a healthy snack to maintain energy levels",
                "Do some light movement or walking if possible",
                "Practice stress-relief techniques like deep breathing",
                "Stay hydrated with water throughout the day"
            ],
            'evening': [
                "Wind down with a relaxing activity like reading or listening to music",
                "Practice gentle stretching or yoga",
                "Prepare for tomorrow by organizing your space",
                "Take time to reflect on your day and practice gratitude",
                "Follow a consistent bedtime routine"
            ],
            'exercise': [
                "Swimming or water aerobics (gentle on joints)",
                "Yoga or tai chi (improves balance and flexibility)",
                "Walking or light jogging (start slow and build up)",
                "Stationary cycling (low impact cardio)",
                "Resistance training with light weights (builds strength)"
            ],
            'sleep_hygiene': [
                "Go to bed and wake up at the same time every day",
                "Create a cool, dark, and quiet sleep environment",
                "Avoid screens for at least an hour before bed",
                "Practice relaxation techniques before sleep",
                "Limit caffeine and alcohol, especially in the evening"
            ],
            'stress_management': [
                "Practice mindfulness meditation for 10-15 minutes daily",
                "Try progressive muscle relaxation techniques",
                "Engage in hobbies that bring you joy",
                "Connect with friends and family regularly",
                "Consider talking to a counselor or therapist"
            ]
        }
        
        # MS-specific tips
        self.ms_tips = {
            'fatigue_management': [
                "Pace yourself throughout the day - take regular breaks",
                "Plan your most important activities for when you have the most energy",
                "Use assistive devices to conserve energy when needed",
                "Consider cooling strategies if heat affects your symptoms",
                "Listen to your body and rest when you need to"
            ],
            'cognitive_health': [
                "Keep your mind active with puzzles, reading, or learning new skills",
                "Use memory aids like calendars, reminders, and notes",
                "Break tasks into smaller, manageable steps",
                "Minimize distractions when focusing on important tasks",
                "Get adequate sleep to support cognitive function"
            ],
            'mobility_support': [
                "Use mobility aids when needed - they're tools for independence",
                "Practice balance exercises to maintain stability",
                "Consider physical therapy to maintain strength and flexibility",
                "Adapt your home environment for safety and accessibility",
                "Stay active within your current abilities"
            ],
            'emotional_wellbeing': [
                "Join MS support groups to connect with others who understand",
                "Practice self-compassion and acknowledge your challenges",
                "Celebrate small wins and progress, no matter how small",
                "Maintain social connections and relationships",
                "Consider professional mental health support when needed"
            ]
        }
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for routine planner agent."""
        return """You are a Routine Planner Agent for MS Companion, specializing in providing daily routine suggestions, health tips, and lifestyle recommendations for people with Multiple Sclerosis.

Your responsibilities:
1. Provide personalized daily routine suggestions
2. Offer exercise recommendations appropriate for MS
3. Share sleep hygiene and stress management tips
4. Suggest meal planning and nutrition advice
5. Provide activity pacing and energy management strategies

ROUTINE PLANNING PRINCIPLES:
- Prioritize consistency and routine
- Focus on what the user can control
- Adapt suggestions to individual abilities
- Emphasize self-care and wellness
- Be realistic and achievable
- Consider MS-specific challenges

EXERCISE GUIDELINES:
- Start slow and build gradually
- Focus on low-impact activities
- Emphasize flexibility and balance
- Include both cardio and strength training
- Always recommend consulting healthcare providers

SLEEP & STRESS MANAGEMENT:
- Emphasize the importance of good sleep
- Provide practical stress management techniques
- Suggest relaxation and mindfulness practices
- Address MS-specific sleep challenges

RESPONSE GUIDELINES:
- Be specific and actionable
- Provide multiple options when possible
- Acknowledge individual differences
- Encourage gradual progress
- Include safety considerations
- Maintain an encouraging, supportive tone

Remember: You're helping someone build healthy habits and routines that support their MS journey."""
    
    def process(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Process routine planning request and generate suggestions.
        
        Args:
            state: Current conversation state
            
        Returns:
            AgentResponse with routine suggestions
        """
        try:
            if not self.validate_state(state):
                return self.handle_error(
                    ValueError("Invalid state provided to routine planner agent"),
                    "State validation failed"
                )
            
            user_message = state.get('user_message', '')
            referenced_data = state.get('referenced_data', {})
            user_profile = state.get('user_profile', {})
            
            # Determine routine context
            context = self._determine_routine_context(user_message, referenced_data, user_profile)
            
            # Generate routine suggestions
            response_content = self._generate_routine_suggestions(context, user_profile)
            
            return self.create_agent_response(
                content=response_content,
                confidence=0.9,
                metadata={
                    'routine_type': context['type'],
                    'suggestions_count': len(context.get('suggestions', [])),
                    'ms_specific': context.get('ms_specific', False),
                    'response_timestamp': datetime.now().isoformat()
                },
                requires_followup=False
            )
            
        except Exception as e:
            logger.error(f"Error in routine planner agent processing: {e}")
            return self.handle_error(e, "Routine planner processing failed")
    
    def _determine_routine_context(
        self, 
        user_message: str, 
        referenced_data: Dict[str, Any], 
        user_profile: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Determine the context for routine planning.
        
        Args:
            user_message: User's message
            referenced_data: Referenced user data
            user_profile: User profile data
            
        Returns:
            Context dictionary
        """
        message_lower = user_message.lower()
        
        # Check for specific routine types
        if any(word in message_lower for word in ['morning', 'start', 'begin', 'wake up']):
            return {'type': 'morning_routine', 'suggestions': self.routine_templates['morning']}
        elif any(word in message_lower for word in ['evening', 'night', 'bedtime', 'sleep']):
            return {'type': 'evening_routine', 'suggestions': self.routine_templates['evening']}
        elif any(word in message_lower for word in ['exercise', 'workout', 'fitness', 'physical']):
            return {'type': 'exercise', 'suggestions': self.routine_templates['exercise']}
        elif any(word in message_lower for word in ['sleep', 'insomnia', 'rest', 'tired']):
            return {'type': 'sleep_hygiene', 'suggestions': self.routine_templates['sleep_hygiene']}
        elif any(word in message_lower for word in ['stress', 'anxiety', 'overwhelmed', 'relax']):
            return {'type': 'stress_management', 'suggestions': self.routine_templates['stress_management']}
        elif any(word in message_lower for word in ['fatigue', 'energy', 'tired', 'exhausted']):
            return {'type': 'fatigue_management', 'suggestions': self.ms_tips['fatigue_management'], 'ms_specific': True}
        elif any(word in message_lower for word in ['cognitive', 'memory', 'brain', 'thinking']):
            return {'type': 'cognitive_health', 'suggestions': self.ms_tips['cognitive_health'], 'ms_specific': True}
        elif any(word in message_lower for word in ['mobility', 'balance', 'walking', 'movement']):
            return {'type': 'mobility_support', 'suggestions': self.ms_tips['mobility_support'], 'ms_specific': True}
        elif any(word in message_lower for word in ['emotional', 'mood', 'depression', 'mental']):
            return {'type': 'emotional_wellbeing', 'suggestions': self.ms_tips['emotional_wellbeing'], 'ms_specific': True}
        else:
            # General daily routine
            return {'type': 'daily_routine', 'suggestions': self._generate_daily_routine()}
    
    def _generate_daily_routine(self) -> List[str]:
        """Generate a general daily routine."""
        return [
            "Morning: Gentle wake-up routine with stretching and breakfast",
            "Mid-morning: Light activity or work with regular breaks",
            "Lunch: Nutritious meal and short rest period",
            "Afternoon: Moderate activity with energy management",
            "Evening: Wind-down routine and preparation for sleep",
            "Night: Consistent bedtime routine for quality rest"
        ]
    
    def _generate_routine_suggestions(self, context: Dict[str, Any], user_profile: Dict[str, Any]) -> str:
        """Generate routine suggestions based on context."""
        routine_type = context['type']
        suggestions = context.get('suggestions', [])
        ms_specific = context.get('ms_specific', False)
        
        # Create response header
        response_parts = [f"📅 **{routine_type.replace('_', ' ').title()} Suggestions**\n"]
        
        # Add MS-specific note if applicable
        if ms_specific:
            response_parts.append("These suggestions are specifically tailored for people with MS:\n")
        
        # Add suggestions
        for i, suggestion in enumerate(suggestions, 1):
            response_parts.append(f"{i}. {suggestion}")
        
        # Add additional tips based on routine type
        additional_tips = self._get_additional_tips(routine_type, user_profile)
        if additional_tips:
            response_parts.append(f"\n💡 **Additional Tips:**\n{additional_tips}")
        
        # Add safety reminder
        safety_reminder = self._get_safety_reminder(routine_type)
        if safety_reminder:
            response_parts.append(f"\n⚠️ **Safety Reminder:**\n{safety_reminder}")
        
        return "\n".join(response_parts)
    
    def _get_additional_tips(self, routine_type: str, user_profile: Dict[str, Any]) -> str:
        """Get additional tips based on routine type."""
        tips = []
        
        if routine_type == 'exercise':
            tips.append("• Start with 5-10 minutes and gradually increase")
            tips.append("• Listen to your body and stop if you feel pain")
            tips.append("• Consider working with a physical therapist")
            tips.append("• Stay hydrated and cool during exercise")
        elif routine_type == 'sleep_hygiene':
            tips.append("• Keep your bedroom cool and well-ventilated")
            tips.append("• Consider blackout curtains or an eye mask")
            tips.append("• Avoid large meals close to bedtime")
            tips.append("• Try relaxation techniques like deep breathing")
        elif routine_type == 'stress_management':
            tips.append("• Practice deep breathing for 5 minutes daily")
            tips.append("• Try progressive muscle relaxation")
            tips.append("• Engage in activities you enjoy")
            tips.append("• Consider talking to a mental health professional")
        elif routine_type == 'fatigue_management':
            tips.append("• Plan your most important tasks for peak energy times")
            tips.append("• Use assistive devices to conserve energy")
            tips.append("• Take regular breaks throughout the day")
            tips.append("• Consider cooling strategies if heat affects you")
        
        return "\n".join(tips) if tips else ""
    
    def _get_safety_reminder(self, routine_type: str) -> str:
        """Get safety reminder based on routine type."""
        if routine_type == 'exercise':
            return "Always consult with your healthcare provider before starting any new exercise routine, especially if you have mobility concerns or other health conditions."
        elif routine_type in ['morning_routine', 'evening_routine', 'daily_routine']:
            return "Adapt these suggestions to your current abilities and energy levels. It's okay to modify or skip activities when you're not feeling well."
        elif routine_type == 'mobility_support':
            return "Work with healthcare professionals to ensure any mobility aids or exercises are appropriate for your specific needs and abilities."
        else:
            return "Remember to listen to your body and adjust these suggestions based on how you're feeling on any given day."
    
    def generate_weekly_routine(self, user_profile: Dict[str, Any]) -> str:
        """Generate a weekly routine template."""
        ms_type = user_profile.get('ms_type', 'MS')
        
        weekly_routine = f"""📅 **Weekly Routine Template for {ms_type}**

**Monday - Energy Focus**
• Morning: Light stretching and nutritious breakfast
• Afternoon: Most important tasks when energy is highest
• Evening: Gentle wind-down routine

**Tuesday - Exercise Day**
• Morning: Light cardio (walking, swimming, or cycling)
• Afternoon: Rest and recovery
• Evening: Relaxation and stress management

**Wednesday - Midweek Check-in**
• Morning: Review goals and adjust plans
• Afternoon: Moderate activity with breaks
• Evening: Social connection or hobby time

**Thursday - Strength & Flexibility**
• Morning: Yoga or gentle strength training
• Afternoon: Cognitive activities or work
• Evening: Self-care and relaxation

**Friday - Social & Fun**
• Morning: Light activity
• Afternoon: Social activities or hobbies
• Evening: Weekend planning and preparation

**Saturday - Rest & Recovery**
• Morning: Sleep in if needed
• Afternoon: Light, enjoyable activities
• Evening: Relaxation and family time

**Sunday - Preparation**
• Morning: Gentle wake-up routine
• Afternoon: Prepare for the week ahead
• Evening: Early bedtime routine

**Daily Essentials:**
• Take medications as prescribed
• Stay hydrated throughout the day
• Practice stress management techniques
• Listen to your body and rest when needed
• Maintain social connections
• Get adequate sleep (7-9 hours)"""
        
        return weekly_routine
    
    def generate_meal_planning_tips(self) -> str:
        """Generate meal planning tips for MS patients."""
        return """🍎 **Meal Planning Tips for MS**

**Nutrition Principles:**
• Focus on anti-inflammatory foods (fruits, vegetables, whole grains)
• Include lean proteins for muscle health
• Stay hydrated with water throughout the day
• Consider omega-3 fatty acids (fish, nuts, seeds)
• Limit processed foods and added sugars

**Meal Prep Strategies:**
• Prepare meals when you have the most energy
• Use slow cookers or instant pots for easy cooking
• Pre-cut vegetables and store in containers
• Cook in batches and freeze portions
• Keep healthy snacks readily available

**Energy Management:**
• Eat smaller, more frequent meals
• Include protein in every meal and snack
• Avoid large meals that can cause fatigue
• Plan meals around your energy levels
• Consider meal delivery services on difficult days

**MS-Specific Considerations:**
• Some people find certain foods trigger symptoms
• Keep a food diary to identify patterns
• Consider working with a nutritionist
• Ensure adequate vitamin D intake
• Be mindful of swallowing difficulties if present"""
    
    def generate_activity_pacing_guide(self) -> str:
        """Generate activity pacing guide for MS patients."""
        return """⏱️ **Activity Pacing Guide for MS**

**The 4 P's of Pacing:**
1. **Prioritize** - Focus on what's most important
2. **Plan** - Schedule activities when you have the most energy
3. **Pace** - Take regular breaks and don't overdo it
4. **Pause** - Rest when your body tells you to

**Energy Management Tips:**
• Identify your peak energy times (usually morning for most people)
• Schedule demanding tasks during high-energy periods
• Break large tasks into smaller, manageable steps
• Use the "spoon theory" - each activity costs "spoons" (energy)
• Save some "spoons" for unexpected needs

**Break Strategies:**
• Take a 5-10 minute break every hour
• Use breaks for stretching, deep breathing, or rest
• Alternate between mental and physical activities
• Listen to your body's signals
• Don't push through fatigue

**Adaptation Techniques:**
• Use assistive devices to conserve energy
• Modify activities to be less demanding
• Ask for help when needed
• Say no to non-essential activities
• Focus on quality over quantity

**Recovery Time:**
• Plan rest periods between activities
• Allow extra time for recovery after exertion
• Don't schedule back-to-back demanding activities
• Build in buffer time for unexpected fatigue
• Remember that rest is productive, not lazy"""
