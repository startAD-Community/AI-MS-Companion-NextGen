# Patient Dashboard - Feature PRD

## Purpose
Personalized dashboard providing MS patients with a comprehensive overview of their health status, quick actions, and AI insights.

## User Stories
- As a patient, I want to see my daily health summary at a glance
- As a patient, I want quick access to log symptoms and mood
- As a patient, I want to see my journaling streak and progress
- As a patient, I want AI insights about my health patterns

## Functional Requirements

### Dashboard Layout
- **Welcome Header**: Personalized greeting with user name and current streak
- **Quick Actions Grid**: 4 main action buttons (Log Symptoms, AI Companion, Medications, Health Trends)
- **Today's Status Card**: Current mood and energy levels with visual indicators
- **AI Insights Card**: Personalized health insights and recommendations
- **Recent Entries**: List of last 5 journal entries with mood indicators
- **Health Tips**: Daily rotating health tips and MS-specific advice

### Data Display
- **Mood Visualization**: Color-coded mood indicators (1-5 scale)
- **Energy Levels**: Visual energy status with appropriate colors
- **Journal Streak**: Consecutive days of journaling
- **AI Chat Count**: Number of conversations with AI companion
- **Recent Activity**: Chronological list of recent journal entries

### Interactive Elements
- **Quick Action Buttons**: Direct navigation to key features
- **Entry Preview**: Hover/click to see full journal entry details
- **Status Indicators**: Real-time health status with appropriate styling
- **Progress Tracking**: Visual representation of health journey

## Technical Requirements

### Data Sources
- **JournalEntry**: Recent entries, mood levels, energy levels
- **ChatMessage**: AI conversation count and insights
- **User Profile**: Personal information and preferences
- **Health Goals**: Progress tracking and achievements

### Performance
- **Load Time**: <2 seconds for dashboard rendering
- **Real-time Updates**: Live data refresh every 5 minutes
- **Caching**: Cache frequently accessed data for performance
- **Responsive Design**: Optimized for mobile and desktop

### Security
- **Data Privacy**: Only show user's own data
- **Encrypted Fields**: Secure display of sensitive information
- **Access Control**: Role-based access verification
- **Audit Logging**: Track dashboard access and interactions

## Success Metrics
- **Engagement**: 80%+ daily active users
- **Quick Actions**: 60%+ users use quick action buttons daily
- **Retention**: 70%+ users return to dashboard within 24 hours
- **Satisfaction**: 4.5+ star rating for dashboard experience

## Future Enhancements
- **Customizable Widgets**: User-configurable dashboard layout
- **Real-time Notifications**: Live updates for important events
- **Predictive Insights**: AI-powered health predictions
- **Social Features**: Optional sharing with caregivers



