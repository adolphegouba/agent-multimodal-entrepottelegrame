#!/usr/bin/env python3
"""
Test de diagnostic du bot
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

print("🔍 DIAGNOSTIC DU BOT")
print("=" * 50)

# 1. Test du token
token = os.getenv('TELEGRAM_BOT_TOKEN')
if token:
    print(f"✅ Token trouvé: {token[:10]}...")
else:
    print("❌ Token NON trouvé!")
    sys.exit(1)

# 2. Test des imports Telegram
try:
    from telegram.ext import Application, CommandHandler, MessageHandler, filters
    print("✅ python-telegram-bot importé")
except ImportError as e:
    print(f"❌ Erreur import telegram: {e}")
    sys.exit(1)

# 3. Test de l'agent Ollama
try:
    from ollama_agent import OllamaEnhancedAgent
    print("✅ Import agent réussi")
    
    agent = OllamaEnhancedAgent()
    print("✅ Agent Ollama initialisé")
    
    # Test de l'agent avec un message simple
    test_response = agent.process_message("test")
    print(f"✅ Test agent: {test_response['success']}")
    
except ImportError as e:
    print(f"❌ Erreur import agent: {e}")
except Exception as e:
    print(f"❌ Erreur initialisation agent: {e}")

print("=" * 50)
print("🎯 Si tout est ✅, le bot devrait fonctionner!")
print("💡 Allez sur Telegram et envoyez '/start' à votre bot")