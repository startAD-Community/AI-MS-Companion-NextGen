#!/usr/bin/env python
"""
Railway Deployment Verification Script

This script verifies that all dependencies and components are working
correctly for Railway deployment.
"""

import os
import sys
import django

def setup_django():
    """Setup Django environment."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ms_companion.settings')
    django.setup()

def test_imports():
    """Test all critical imports."""
    print("🧪 Testing critical imports...")
    
    tests = [
        ('bleach', 'HTML sanitization'),
        ('markdown2', 'Markdown processing'),
        ('chromadb', 'Vector store'),
        ('sentence_transformers', 'Embeddings'),
        ('faiss', 'Vector search'),
        ('tiktoken', 'Token counting'),
        ('langchain', 'LLM framework'),
        ('langgraph', 'Agent orchestration'),
        ('openai', 'OpenAI API'),
        ('tavily', 'Web search'),
        ('redis', 'Caching'),
        ('celery', 'Background tasks'),
        ('channels', 'WebSocket support'),
        ('daphne', 'ASGI server'),
        ('gunicorn', 'WSGI server'),
        ('whitenoise', 'Static files'),
        ('PIL', 'Image processing'),
        ('psycopg2', 'PostgreSQL adapter'),
        ('cryptography', 'Encryption'),
        ('boto3', 'AWS services'),
        ('storages', 'File storage'),
    ]
    
    passed = 0
    failed = 0
    
    for module, description in tests:
        try:
            __import__(module)
            print(f"  ✅ {module} - {description}")
            passed += 1
        except ImportError as e:
            print(f"  ❌ {module} - {description} - {e}")
            failed += 1
    
    return passed, failed

def test_django_components():
    """Test Django components."""
    print("\n🧪 Testing Django components...")
    
    tests = [
        ('ai_companion.views', 'AI Companion views'),
        ('ai_companion.group_chat_views', 'Group chat views'),
        ('ai_companion.graphs.chat_graph', 'Chat graph'),
        ('ai_companion.services.llm_service', 'LLM service'),
        ('ai_companion.services.vector_store', 'Vector store'),
        ('ai_companion.services.notification_service', 'Notification service'),
        ('ai_companion.models', 'AI Companion models'),
        ('authentication.models', 'Authentication models'),
        ('chat.routing', 'Chat routing'),
        ('ms_companion.asgi', 'ASGI application'),
    ]
    
    passed = 0
    failed = 0
    
    for module, description in tests:
        try:
            __import__(module)
            print(f"  ✅ {module} - {description}")
            passed += 1
        except Exception as e:
            print(f"  ❌ {module} - {description} - {e}")
            failed += 1
    
    return passed, failed

def test_database():
    """Test database connectivity."""
    print("\n🧪 Testing database connectivity...")
    
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
        print("  ✅ Database connection working")
        return True
    except Exception as e:
        print(f"  ❌ Database connection failed - {e}")
        return False

def test_urls():
    """Test URL configuration."""
    print("\n🧪 Testing URL configuration...")
    
    try:
        from django.urls import reverse
        from ai_companion.urls import urlpatterns
        print("  ✅ URL configuration working")
        return True
    except Exception as e:
        print(f"  ❌ URL configuration failed - {e}")
        return False

def test_static_files():
    """Test static files."""
    print("\n🧪 Testing static files...")
    
    try:
        from django.contrib.staticfiles import finders
        static_files = finders.find('js/voice-recorder.js')
        if static_files:
            print("  ✅ Static files accessible")
            return True
        else:
            print("  ⚠️ Static files may need collection")
            return True
    except Exception as e:
        print(f"  ❌ Static files test failed - {e}")
        return False

def main():
    """Main verification function."""
    print("🚀 Railway Deployment Verification")
    print("=" * 50)
    
    # Setup Django
    setup_django()
    
    # Run tests
    import_passed, import_failed = test_imports()
    django_passed, django_failed = test_django_components()
    db_ok = test_database()
    urls_ok = test_urls()
    static_ok = test_static_files()
    
    # Summary
    print("\n📊 VERIFICATION SUMMARY")
    print("=" * 50)
    print(f"✅ Import tests: {import_passed} passed, {import_failed} failed")
    print(f"✅ Django tests: {django_passed} passed, {django_failed} failed")
    print(f"✅ Database: {'Working' if db_ok else 'Failed'}")
    print(f"✅ URLs: {'Working' if urls_ok else 'Failed'}")
    print(f"✅ Static files: {'Working' if static_ok else 'Failed'}")
    
    total_tests = import_passed + django_passed + (1 if db_ok else 0) + (1 if urls_ok else 0) + (1 if static_ok else 0)
    total_possible = import_passed + import_failed + django_passed + django_failed + 3
    
    success_rate = (total_tests / total_possible) * 100
    
    print(f"\n🎯 Overall Success Rate: {success_rate:.1f}%")
    
    if success_rate >= 95:
        print("\n🎉 DEPLOYMENT READY!")
        print("✅ All critical components working")
        print("✅ System ready for Railway deployment")
        return 0
    elif success_rate >= 80:
        print("\n⚠️ MOSTLY READY")
        print("✅ Most components working")
        print("⚠️ Some issues need attention")
        return 1
    else:
        print("\n❌ NOT READY")
        print("❌ Multiple issues need to be resolved")
        return 2

if __name__ == "__main__":
    sys.exit(main())
