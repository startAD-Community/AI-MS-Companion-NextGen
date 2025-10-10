from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Get an item from a dictionary using a key."""
    if dictionary and key in dictionary:
        return dictionary[key]
    return None

@register.filter
def get_symptom_value(entry_symptoms, category_name):
    """Get symptom value for a specific category from entry symptoms."""
    if entry_symptoms and category_name in entry_symptoms:
        return entry_symptoms[category_name]
    return 0



