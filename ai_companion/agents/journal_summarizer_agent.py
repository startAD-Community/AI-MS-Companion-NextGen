"""
Journal Summarizer Agent for AI Companion

Analyzes journal entries and extracts patterns, trends, and insights
for MS patients to better understand their condition.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from statistics import mean, median

from .base_agent import BaseAgent, AgentResponse

logger = logging.getLogger(__name__)


class JournalSummarizerAgent(BaseAgent):
    """
    Journal summarizer agent for analyzing user journal entries.
    
    This agent is responsible for:
    - Analyzing journal entries for patterns
    - Extracting mood and symptom correlations
    - Generating insights and trends
    - Providing personalized recommendations
    """
    
    def __init__(self):
        super().__init__(
            agent_name="journal_summarizer",
            system_prompt=self._get_system_prompt()
        )
    
    def _get_system_prompt(self) -> str:
        """Get system prompt for journal summarizer agent."""
        return """You are a Journal Summarizer Agent for MS Companion, specializing in analyzing journal entries to identify patterns and provide insights.

Your responsibilities:
1. Analyze journal entries for patterns and trends
2. Identify correlations between mood, symptoms, and activities
3. Extract meaningful insights from user data
4. Provide personalized recommendations based on patterns
5. Maintain a supportive, understanding tone

ANALYSIS FOCUS:
- Mood patterns and triggers
- Symptom severity trends
- Sleep quality correlations
- Energy level patterns
- Medication effectiveness
- Weather impact on symptoms
- Stress and symptom relationships

RESPONSE GUIDELINES:
- Be specific about patterns you identify
- Use data to support your insights
- Provide actionable recommendations
- Acknowledge the user's experiences
- Be encouraging about positive patterns
- Suggest areas for improvement

Remember: You're helping someone understand their MS journey better through their own data."""
    
    def process(self, state: Dict[str, Any]) -> AgentResponse:
        """
        Process journal entries and generate insights.
        
        Args:
            state: Current conversation state
            
        Returns:
            AgentResponse with journal analysis
        """
        try:
            if not self.validate_state(state):
                return self.handle_error(
                    ValueError("Invalid state provided to journal summarizer agent"),
                    "State validation failed"
                )
            
            # Get referenced journal data
            referenced_data = state.get('referenced_data', {})
            journal_entries = referenced_data.get('journals', [])
            
            if not journal_entries:
                return self._handle_no_journal_data(state)
            
            # Analyze journal entries
            analysis = self._analyze_journal_entries(journal_entries)
            
            # Generate insights
            insights = self._generate_insights(analysis, journal_entries)
            
            # Create response
            response_content = self._format_analysis_response(insights, analysis)
            
            return self.create_agent_response(
                content=response_content,
                confidence=0.9,
                metadata={
                    'entries_analyzed': len(journal_entries),
                    'patterns_found': len(insights.get('patterns', [])),
                    'analysis_timestamp': datetime.now().isoformat()
                },
                sources=self._extract_sources(journal_entries),
                requires_followup=False
            )
            
        except Exception as e:
            logger.error(f"Error in journal summarizer agent processing: {e}")
            return self.handle_error(e, "Journal summarizer processing failed")
    
    def _analyze_journal_entries(self, journal_entries: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze journal entries for patterns and trends.
        
        Args:
            journal_entries: List of journal entry dictionaries
            
        Returns:
            Analysis results dictionary
        """
        if not journal_entries:
            return {}
        
        # Extract metrics
        mood_levels = [entry.get('mood_level') for entry in journal_entries if entry.get('mood_level') is not None]
        energy_levels = [entry.get('energy_level') for entry in journal_entries if entry.get('energy_level') is not None]
        symptom_severities = [entry.get('symptom_severity') for entry in journal_entries if entry.get('symptom_severity') is not None]
        sleep_qualities = [entry.get('sleep_quality') for entry in journal_entries if entry.get('sleep_quality') is not None]
        stress_levels = [entry.get('stress_level') for entry in journal_entries if entry.get('stress_level') is not None]
        
        # Calculate statistics
        analysis = {
            'total_entries': len(journal_entries),
            'date_range': self._get_date_range(journal_entries),
            'mood_analysis': self._analyze_metric(mood_levels, 'mood'),
            'energy_analysis': self._analyze_metric(energy_levels, 'energy'),
            'symptom_analysis': self._analyze_metric(symptom_severities, 'symptoms'),
            'sleep_analysis': self._analyze_metric(sleep_qualities, 'sleep'),
            'stress_analysis': self._analyze_metric(stress_levels, 'stress'),
            'patterns': self._identify_patterns(journal_entries),
            'correlations': self._find_correlations(journal_entries)
        }
        
        return analysis
    
    def _analyze_metric(self, values: List[float], metric_name: str) -> Dict[str, Any]:
        """
        Analyze a specific metric (mood, energy, etc.).
        
        Args:
            values: List of metric values
            metric_name: Name of the metric
            
        Returns:
            Analysis dictionary
        """
        if not values:
            return {'status': 'no_data', 'message': f'No {metric_name} data available'}
        
        avg_value = mean(values)
        median_value = median(values)
        min_value = min(values)
        max_value = max(values)
        
        # Determine trend (simplified)
        if len(values) >= 3:
            recent_avg = mean(values[-3:])
            earlier_avg = mean(values[:3])
            trend = 'improving' if recent_avg > earlier_avg else 'declining' if recent_avg < earlier_avg else 'stable'
        else:
            trend = 'insufficient_data'
        
        return {
            'average': round(avg_value, 2),
            'median': round(median_value, 2),
            'min': min_value,
            'max': max_value,
            'trend': trend,
            'data_points': len(values)
        }
    
    def _identify_patterns(self, journal_entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Identify patterns in journal entries.
        
        Args:
            journal_entries: List of journal entries
            
        Returns:
            List of identified patterns
        """
        patterns = []
        
        # Pattern: Low mood on certain days
        low_mood_entries = [entry for entry in journal_entries if entry.get('mood_level', 5) <= 3]
        if len(low_mood_entries) > len(journal_entries) * 0.3:  # More than 30% of entries
            patterns.append({
                'type': 'mood_pattern',
                'description': 'Frequent low mood periods',
                'frequency': f'{len(low_mood_entries)} out of {len(journal_entries)} entries',
                'severity': 'moderate' if len(low_mood_entries) < len(journal_entries) * 0.5 else 'high'
            })
        
        # Pattern: Sleep quality issues
        poor_sleep_entries = [entry for entry in journal_entries if entry.get('sleep_quality', 5) <= 3]
        if len(poor_sleep_entries) > len(journal_entries) * 0.25:  # More than 25% of entries
            patterns.append({
                'type': 'sleep_pattern',
                'description': 'Frequent sleep quality issues',
                'frequency': f'{len(poor_sleep_entries)} out of {len(journal_entries)} entries',
                'severity': 'moderate' if len(poor_sleep_entries) < len(journal_entries) * 0.4 else 'high'
            })
        
        # Pattern: High stress levels
        high_stress_entries = [entry for entry in journal_entries if entry.get('stress_level', 5) >= 7]
        if len(high_stress_entries) > len(journal_entries) * 0.3:  # More than 30% of entries
            patterns.append({
                'type': 'stress_pattern',
                'description': 'Frequent high stress periods',
                'frequency': f'{len(high_stress_entries)} out of {len(journal_entries)} entries',
                'severity': 'moderate' if len(high_stress_entries) < len(journal_entries) * 0.5 else 'high'
            })
        
        # Pattern: Weather sensitivity
        weather_impact_entries = [entry for entry in journal_entries if entry.get('weather_impact') and entry.get('weather_impact') != 'none']
        if len(weather_impact_entries) > len(journal_entries) * 0.2:  # More than 20% of entries
            patterns.append({
                'type': 'weather_sensitivity',
                'description': 'Weather appears to affect symptoms',
                'frequency': f'{len(weather_impact_entries)} out of {len(journal_entries)} entries',
                'severity': 'moderate'
            })
        
        return patterns
    
    def _find_correlations(self, journal_entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Find correlations between different metrics.
        
        Args:
            journal_entries: List of journal entries
            
        Returns:
            List of correlations
        """
        correlations = []
        
        # Simple correlation analysis
        mood_energy_pairs = [(entry.get('mood_level'), entry.get('energy_level')) 
                            for entry in journal_entries 
                            if entry.get('mood_level') is not None and entry.get('energy_level') is not None]
        
        if len(mood_energy_pairs) >= 5:
            # Calculate simple correlation
            mood_values = [pair[0] for pair in mood_energy_pairs]
            energy_values = [pair[1] for pair in mood_energy_pairs]
            
            # Simple correlation check
            mood_energy_corr = self._simple_correlation(mood_values, energy_values)
            if abs(mood_energy_corr) > 0.5:  # Strong correlation
                correlations.append({
                    'type': 'mood_energy_correlation',
                    'description': f'Strong correlation between mood and energy (r={mood_energy_corr:.2f})',
                    'strength': 'strong' if abs(mood_energy_corr) > 0.7 else 'moderate',
                    'direction': 'positive' if mood_energy_corr > 0 else 'negative'
                })
        
        return correlations
    
    def _simple_correlation(self, x_values: List[float], y_values: List[float]) -> float:
        """
        Calculate simple correlation coefficient.
        
        Args:
            x_values: First variable values
            y_values: Second variable values
            
        Returns:
            Correlation coefficient
        """
        if len(x_values) != len(y_values) or len(x_values) < 2:
            return 0.0
        
        n = len(x_values)
        sum_x = sum(x_values)
        sum_y = sum(y_values)
        sum_xy = sum(x * y for x, y in zip(x_values, y_values))
        sum_x2 = sum(x * x for x in x_values)
        sum_y2 = sum(y * y for y in y_values)
        
        numerator = n * sum_xy - sum_x * sum_y
        denominator = ((n * sum_x2 - sum_x * sum_x) * (n * sum_y2 - sum_y * sum_y)) ** 0.5
        
        if denominator == 0:
            return 0.0
        
        return numerator / denominator
    
    def _get_date_range(self, journal_entries: List[Dict[str, Any]]) -> Dict[str, str]:
        """
        Get date range of journal entries.
        
        Args:
            journal_entries: List of journal entries
            
        Returns:
            Date range dictionary
        """
        if not journal_entries:
            return {'start': None, 'end': None}
        
        dates = []
        for entry in journal_entries:
            if entry.get('entry_date'):
                dates.append(entry['entry_date'])
        
        if not dates:
            return {'start': None, 'end': None}
        
        return {
            'start': min(dates),
            'end': max(dates)
        }
    
    def _generate_insights(self, analysis: Dict[str, Any], journal_entries: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate insights from analysis.
        
        Args:
            analysis: Analysis results
            journal_entries: Original journal entries
            
        Returns:
            Insights dictionary
        """
        insights = {
            'summary': self._generate_summary(analysis),
            'recommendations': self._generate_recommendations(analysis),
            'positive_observations': self._find_positive_observations(analysis),
            'areas_for_improvement': self._identify_improvement_areas(analysis)
        }
        
        return insights
    
    def _generate_summary(self, analysis: Dict[str, Any]) -> str:
        """Generate summary of analysis."""
        total_entries = analysis.get('total_entries', 0)
        date_range = analysis.get('date_range', {})
        
        summary_parts = [
            f"Based on your {total_entries} journal entries"
        ]
        
        if date_range.get('start') and date_range.get('end'):
            summary_parts.append(f"from {date_range['start']} to {date_range['end']}")
        
        # Add key findings
        mood_analysis = analysis.get('mood_analysis', {})
        if mood_analysis.get('trend') != 'insufficient_data':
            summary_parts.append(f"your mood has been {mood_analysis['trend']} (average: {mood_analysis['average']}/10)")
        
        sleep_analysis = analysis.get('sleep_analysis', {})
        if sleep_analysis.get('trend') != 'insufficient_data':
            summary_parts.append(f"sleep quality has been {sleep_analysis['trend']} (average: {sleep_analysis['average']}/10)")
        
        return ", ".join(summary_parts) + "."
    
    def _generate_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis."""
        recommendations = []
        
        patterns = analysis.get('patterns', [])
        for pattern in patterns:
            if pattern['type'] == 'sleep_pattern':
                recommendations.append("Consider establishing a consistent bedtime routine to improve sleep quality")
            elif pattern['type'] == 'stress_pattern':
                recommendations.append("Try incorporating stress management techniques like meditation or deep breathing")
            elif pattern['type'] == 'mood_pattern':
                recommendations.append("Consider discussing mood changes with your healthcare provider")
            elif pattern['type'] == 'weather_sensitivity':
                recommendations.append("Monitor weather patterns and plan activities accordingly")
        
        # Add general recommendations based on trends
        mood_analysis = analysis.get('mood_analysis', {})
        if mood_analysis.get('trend') == 'declining':
            recommendations.append("Focus on activities that bring you joy and consider reaching out for support")
        
        sleep_analysis = analysis.get('sleep_analysis', {})
        if sleep_analysis.get('trend') == 'declining':
            recommendations.append("Prioritize sleep hygiene and consider discussing sleep issues with your doctor")
        
        return recommendations
    
    def _find_positive_observations(self, analysis: Dict[str, Any]) -> List[str]:
        """Find positive observations in the data."""
        positive_observations = []
        
        mood_analysis = analysis.get('mood_analysis', {})
        if mood_analysis.get('trend') == 'improving':
            positive_observations.append("Your mood has been improving over time")
        
        energy_analysis = analysis.get('energy_analysis', {})
        if energy_analysis.get('trend') == 'improving':
            positive_observations.append("Your energy levels have been increasing")
        
        sleep_analysis = analysis.get('sleep_analysis', {})
        if sleep_analysis.get('average', 0) >= 7:
            positive_observations.append("You're maintaining good sleep quality")
        
        return positive_observations
    
    def _identify_improvement_areas(self, analysis: Dict[str, Any]) -> List[str]:
        """Identify areas for improvement."""
        improvement_areas = []
        
        mood_analysis = analysis.get('mood_analysis', {})
        if mood_analysis.get('average', 5) < 5:
            improvement_areas.append("Mood management and emotional well-being")
        
        sleep_analysis = analysis.get('sleep_analysis', {})
        if sleep_analysis.get('average', 5) < 5:
            improvement_areas.append("Sleep quality and rest")
        
        stress_analysis = analysis.get('stress_analysis', {})
        if stress_analysis.get('average', 5) > 7:
            improvement_areas.append("Stress management and relaxation")
        
        return improvement_areas
    
    def _format_analysis_response(self, insights: Dict[str, Any], analysis: Dict[str, Any]) -> str:
        """Format the analysis response."""
        response_parts = []
        
        # Summary
        response_parts.append(f"📊 **Journal Analysis Summary**\n{insights['summary']}\n")
        
        # Positive observations
        if insights['positive_observations']:
            response_parts.append("✨ **Positive Observations:**")
            for observation in insights['positive_observations']:
                response_parts.append(f"• {observation}")
            response_parts.append("")
        
        # Patterns
        patterns = analysis.get('patterns', [])
        if patterns:
            response_parts.append("🔍 **Patterns Identified:**")
            for pattern in patterns:
                response_parts.append(f"• {pattern['description']} ({pattern['frequency']})")
            response_parts.append("")
        
        # Recommendations
        if insights['recommendations']:
            response_parts.append("💡 **Recommendations:**")
            for recommendation in insights['recommendations']:
                response_parts.append(f"• {recommendation}")
            response_parts.append("")
        
        # Areas for improvement
        if insights['areas_for_improvement']:
            response_parts.append("🎯 **Areas to Focus On:**")
            for area in insights['areas_for_improvement']:
                response_parts.append(f"• {area}")
        
        return "\n".join(response_parts)
    
    def _extract_sources(self, journal_entries: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract sources from journal entries."""
        sources = []
        
        for entry in journal_entries:
            if entry.get('entry_date'):
                sources.append({
                    'type': 'journal_entry',
                    'date': entry['entry_date'],
                    'title': entry.get('title', 'Journal Entry'),
                    'content_preview': entry.get('content', '')[:100] + '...' if entry.get('content') else ''
                })
        
        return sources
    
    def _handle_no_journal_data(self, state: Dict[str, Any]) -> AgentResponse:
        """Handle case when no journal data is available."""
        response_content = """I'd love to analyze your journal entries to provide insights, but I don't see any journal data referenced in your message.

To analyze your journal entries, you can:
• Use @journal:recent to analyze your last 7 days of entries
• Use @journal:all to analyze all your journal entries
• Use @journal:entry-id to analyze a specific entry

Once you reference your journal data, I can help you identify patterns, trends, and insights about your MS journey!"""
        
        return self.create_agent_response(
            content=response_content,
            confidence=0.8,
            metadata={
                'no_data': True,
                'suggestion': 'Use @-mentions to reference journal data'
            },
            requires_followup=True
        )
