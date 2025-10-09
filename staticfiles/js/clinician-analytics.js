/**
 * Clinician Analytics Dashboard JavaScript
 * Handles chart rendering and interactive features
 */

// Chart configuration
const chartConfig = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
        legend: {
            position: 'top',
        },
        tooltip: {
            mode: 'index',
            intersect: false,
        }
    },
    scales: {
        x: {
            display: true,
            title: {
                display: true,
                text: 'Date'
            }
        },
        y: {
            display: true,
            beginAtZero: true
        }
    }
};

// Initialize all charts when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeCharts();
});

function initializeCharts() {
    // Check if trend data exists
    if (typeof trendData === 'undefined' || !trendData.dates || trendData.dates.length === 0) {
        console.log('No trend data available for charts');
        return;
    }

    // Format dates for display
    const formattedDates = trendData.dates.map(date => {
        return new Date(date).toLocaleDateString('en-US', { 
            month: 'short', 
            day: 'numeric' 
        });
    });

    // Initialize Mood & Energy Chart
    initMoodEnergyChart(formattedDates);
    
    // Initialize Symptom Severity Chart
    initSymptomChart(formattedDates);
    
    // Initialize Patient Engagement Chart
    initEngagementChart(formattedDates);
}

function initMoodEnergyChart(dates) {
    const ctx = document.getElementById('moodEnergyChart');
    if (!ctx) return;

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [{
                label: 'Mood Level',
                data: trendData.mood,
                borderColor: 'rgb(75, 192, 192)',
                backgroundColor: 'rgba(75, 192, 192, 0.1)',
                tension: 0.1,
                fill: true
            }, {
                label: 'Energy Level',
                data: trendData.energy,
                borderColor: 'rgb(255, 99, 132)',
                backgroundColor: 'rgba(255, 99, 132, 0.1)',
                tension: 0.1,
                fill: true
            }]
        },
        options: {
            ...chartConfig,
            scales: {
                ...chartConfig.scales,
                y: {
                    ...chartConfig.scales.y,
                    max: 5,
                    title: {
                        display: true,
                        text: 'Level (1-5)'
                    }
                }
            }
        }
    });
}

function initSymptomChart(dates) {
    const ctx = document.getElementById('symptomChart');
    if (!ctx) return;

    new Chart(ctx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [{
                label: 'Symptom Severity',
                data: trendData.symptom_severity,
                borderColor: 'rgb(255, 159, 64)',
                backgroundColor: 'rgba(255, 159, 64, 0.1)',
                tension: 0.1,
                fill: true
            }]
        },
        options: {
            ...chartConfig,
            scales: {
                ...chartConfig.scales,
                y: {
                    ...chartConfig.scales.y,
                    max: 10,
                    title: {
                        display: true,
                        text: 'Severity (1-10)'
                    }
                }
            }
        }
    });
}

function initEngagementChart(dates) {
    const ctx = document.getElementById('engagementChart');
    if (!ctx) return;

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: dates,
            datasets: [{
                label: 'Journal Entries',
                data: trendData.entries_count,
                backgroundColor: 'rgba(54, 162, 235, 0.8)',
                borderColor: 'rgba(54, 162, 235, 1)',
                borderWidth: 1
            }]
        },
        options: {
            ...chartConfig,
            scales: {
                ...chartConfig.scales,
                y: {
                    ...chartConfig.scales.y,
                    title: {
                        display: true,
                        text: 'Number of Entries'
                    }
                }
            }
        }
    });
}

// Time period update function
function updateTimePeriod() {
    const days = document.getElementById('days').value;
    const currentUrl = new URL(window.location);
    currentUrl.searchParams.set('days', days);
    window.location.href = currentUrl.toString();
}

// Export functions for global access
window.updateTimePeriod = updateTimePeriod;
