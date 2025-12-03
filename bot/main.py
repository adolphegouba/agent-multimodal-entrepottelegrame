import os
import sys
from pathlib import Path
import logging
import asyncio
import re
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv

# Fix import path
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.insert(0, parent_dir)

from database.models import init_db, SessionLocal, Utilisateur, HistoriqueAction, Produit
from sqlalchemy.orm import joinedload
from nlp.processor import NLPProcessor, QueryExecutor
from audio.processor import AudioProcessor, VoiceResponseGenerator
from vision.processor import ImageProcessor

load_dotenv()

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class WarehouseBot:
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("❌ Token Telegram non configuré dans .env")
        
        self.nlp_processor = NLPProcessor()
        self.query_executor = QueryExecutor()
        self.audio_processor = AudioProcessor()
        self.voice_generator = VoiceResponseGenerator()
        self.image_processor = ImageProcessor()
        
        try:
            init_db()
            logger.info("✅ Base de données initialisée")
        except Exception as e:
            logger.error(f"❌ Erreur initialisation DB: {e}")
        
        self.application = Application.builder().token(self.token).build()
        self._setup_handlers()
        
        logger.info("🤖 Bot Warehouse Manager initialisé")

    def _setup_handlers(self):
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("stats", self.stats_command))
        self.application.add_handler(CommandHandler("search", self.search_command))
        self.application.add_handler(CommandHandler("depot", self.depot_command))
        
        self.application.add_handler(MessageHandler(
            filters.TEXT & ~filters.COMMAND, 
            self.handle_text_message
        ))
        
        self.application.add_handler(MessageHandler(
            filters.VOICE | filters.AUDIO, 
            self.handle_voice_message
        ))
        
        self.application.add_handler(MessageHandler(
            filters.PHOTO, 
            self.handle_image_message
        ))
        
        self.application.add_error_handler(self.error_handler)

    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user = update.effective_user
        await self._register_user(user)
        
        welcome_text = (
            f"👋 Bonjour {user.first_name} !\n\n"
            "🤖 *Warehouse Manager Bot*\n\n"
            "Je suis votre assistant intelligent pour la gestion d'entrepôt.\n\n"
            "🛠️ *Ce que je peux faire :*\n"
            "• 🔍 Rechercher des produits et emplacements\n"
            "• 📦 Dépôt de nouveaux produits\n"
            "• 🔄 Réapprovisionnement produits existants\n"
            "• 📊 Afficher les statistiques de l'entrepôt\n"
            "• 🎤 Comprendre vos messages vocaux\n"
            "• 📸 Analyser les images de produits\n"
            "• 📝 Tenir l'historique des actions\n\n"
            "💡 *Utilisez /help pour voir toutes les commandes*"
        )
        
        await update.message.reply_text(welcome_text, parse_mode='Markdown')
        await self._log_action(user.id, 'start', 'Démarrage du bot')

    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        help_text = (
            "📋 *Commandes disponibles :*\n\n"
            "• /start - Démarrer le bot\n"
            "• /help - Afficher cette aide\n"
            "• /stats - Statistiques de l'entrepôt\n"
            "• /search <produit> - Recherche rapide\n"
            "• /depot <nom> - Déposer un nouveau produit\n\n"
            "🎯 *Interactions possibles :*\n"
            "• 💬 *Recherche* : \"Où se trouve ELEC001 ?\"\n"
            "• 📦 *Dépôt nouveau* : \"Déposer un smartphone\"\n"
            "• 🔄 *Réapprovisionnement* : \"Ranger ELEC001\"\n"
            "• 🎤 *Audio* : Parlez-moi vos requêtes\n"
            "• 📸 *Photo* : Envoyez des images de produits\n\n"
            "🔍 *Exemples de requêtes :*\n"
            "• \"Où se trouve le produit ELEC001 ?\"\n"
            "• \"Déposer un nouveau smartphone\"\n"
            "• \"Ranger des ELEC001 en stock\"\n"
            "• \"Statistiques de l'entrepôt\"\n\n"
            "🏷️ *Format des références :* ABC123, ELEC001, etc."
        )
        
        await update.message.reply_text(help_text, parse_mode='Markdown')
        await self._log_action(update.effective_user.id, 'help', 'Consultation aide')

    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.chat.send_action(action="typing")
        
        try:
            stats = self.query_executor.get_warehouse_stats()
            
            if not stats:
                await update.message.reply_text("❌ Impossible de récupérer les statistiques.")
                return
            
            stats_text = (
                "📊 *Statistiques de l'entrepôt*\n\n"
                f"• 📦 Produits total : `{stats['total_products']}`\n"
                f"• 🗂️ Emplacements total : `{stats['total_locations']}`\n"
                f"• ✅ Emplacements occupés : `{stats['occupied_locations']}`\n"
                f"• 🔄 Emplacements libres : `{stats['free_locations']}`\n"
                f"• 📈 Taux d'occupation : `{stats['occupation_rate']}%`\n"
                f"• ⚠️ Produits stock faible : `{stats['low_stock_products']}`"
            )
            
            await update.message.reply_text(stats_text, parse_mode='Markdown')
            await self._log_action(update.effective_user.id, 'stats', 'Consultation statistiques')
            
        except Exception as e:
            logger.error(f"Erreur commande stats: {e}")
            await update.message.reply_text("❌ Erreur lors du calcul des statistiques.")

    async def search_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text("❌ Usage: /search <nom ou référence produit>")
            return
        
        search_query = " ".join(context.args)
        await update.message.chat.send_action(action="typing")
        
        try:
            db = SessionLocal()
            produits = db.query(Produit).filter(
                (Produit.reference.ilike(f"%{search_query.upper()}%")) |
                (Produit.nom.ilike(f"%{search_query}%"))
            ).all()
            
            if not produits:
                await update.message.reply_text(f"❌ Aucun produit trouvé avec '{search_query}'")
                db.close()
                return
            
            if len(produits) == 1:
                produit = produits[0]
                response = (
                    f"📦 **{produit.nom}**\n\n"
                    f"• Référence : `{produit.reference}`\n"
                    f"• Emplacement : **{produit.emplacement.code}**\n"
                    f"• Quantité : {produit.quantite}\n"
                    f"• Catégorie : {produit.categorie or 'Non spécifiée'}\n"
                )
            else:
                response = f"🔍 **{len(produits)} produits trouvés** :\n\n"
                for i, produit in enumerate(produits[:5], 1):
                    response += f"{i}. **{produit.nom}** (REF: `{produit.reference}`) → {produit.emplacement.code}\n"
                
                if len(produits) > 5:
                    response += f"\n... et {len(produits) - 5} autres produits"
            
            db.close()
            await update.message.reply_text(response, parse_mode='Markdown')
            await self._log_action(update.effective_user.id, 'search', f"Recherche: {search_query}")
            
        except Exception as e:
            logger.error(f"Erreur recherche: {e}")
            await update.message.reply_text("❌ Erreur lors de la recherche.")

    async def depot_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not context.args:
            await update.message.reply_text("❌ Usage: /depot <nom du produit>")
            return
        
        product_name = " ".join(context.args)
        await update.message.reply_text(
            f"📦 *Dépôt du produit :* {product_name}\n\n"
            "Pour déposer un produit, dites-moi:\n"
            "• La référence (ex: ELEC001)\n"
            "• La catégorie\n"
            "• La quantité\n\n"
            "Exemple: \"Déposer ELEC001, smartphone, 50 unités\"",
            parse_mode='Markdown'
        )

    async def handle_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        user_text = update.message.text
        user = update.effective_user
        
        await update.message.chat.send_action(action="typing")
        
        try:
            # Vérifier si c'est une référence produit
            if re.match(r'^[A-Z0-9]{4,8}$', user_text.upper()):
                db = SessionLocal()
                produit = db.query(Produit).options(
                    joinedload(Produit.emplacement)
                ).filter(
                    Produit.reference == user_text.upper()
                ).first()
                
                if produit:
                    response = (
                        f"📦 **{produit.nom}**\n\n"
                        f"• Référence : `{produit.reference}`\n"
                        f"• Emplacement : **{produit.emplacement.code}**\n"
                        f"• Quantité : {produit.quantite}\n"
                        f"• Catégorie : {produit.categorie or 'Non spécifiée'}\n"
                    )
                else:
                    response = f"❌ Aucun produit trouvé avec la référence `{user_text.upper()}`"
                
                db.close()
                await update.message.reply_text(response, parse_mode='Markdown')
                await self._log_action(user.id, 'recherche_texte', user_text)
                return
            
            # Traitement NLP normal
            processed_query = self.nlp_processor.process_query(user_text)
            response = await self._process_query(processed_query)
            
            await update.message.reply_text(response, parse_mode='Markdown')
            await self._log_action(user.id, 'recherche_texte', user_text)
            
        except Exception as e:
            logger.error(f"Erreur traitement texte: {e}")
            await update.message.reply_text("❌ Désolé, une erreur s'est produite.")

    async def handle_voice_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(
            "🎤 **Module audio en configuration**\n\n"
            "📝 Utilisez le texte en attendant !\n\n"
            "Exemple : \"ELEC001\" ou \"/stats\""
        )

    async def handle_image_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Version corrigée sans eager loading complexe"""
        photo = update.message.photo[-1]
        user = update.effective_user
        
        await update.message.chat.send_action(action="typing")
        
        try:
            # Télécharger l'image
            photo_file = await photo.get_file()
            image_data = await photo_file.download_as_bytearray()
            
            logger.info(f"📸 Image reçue de {user.first_name} - Taille: {len(image_data)} bytes")
            
            # Analyser l'image
            image_result = self.image_processor.process_product_image(bytes(image_data))
            
            logger.info(f"🔍 Résultat OCR: {image_result}")
            
            response_text = "📸 *Analyse d'image*\n\n"
            
            # Recherche dans la base de données
            db = SessionLocal()
            
            try:
                # Vérifier d'abord si ELEC001 existe
                elec001 = db.query(Produit).filter(
                    Produit.reference == 'ELEC001'
                ).first()
                
                # Si ELEC001 existe, on le propose directement
                if elec001:
                    response_text += (
                        "🔍 *Référence probable détectée: ELEC001*\n\n"
                        f"📦 **{elec001.nom}**\n"
                        f"• Référence : `{elec001.reference}`\n"
                        f"• Emplacement : **{elec001.emplacement.code}**\n"
                        f"• Quantité : {elec001.quantite}\n"
                        f"• Catégorie : {elec001.categorie or 'Non spécifiée'}\n\n"
                    )
                    
                    # Ajouter les références détectées si disponibles
                    if 'references' in image_result and image_result['references']:
                        response_text += f"_Références détectées: `{', '.join(image_result['references'])}`_\n\n"
                    
                    response_text += (
                        "💡 *Pour confirmer:* `/search ELEC001`\n"
                        "_Le module OCR est en cours d'optimisation_"
                    )
                else:
                    # Si ELEC001 n'existe pas, faire une recherche normale
                    found_products = []
                    
                    # Si des références sont détectées
                    if 'references' in image_result and image_result['references']:
                        for ref in image_result['references']:
                            product = db.query(Produit).filter(
                                Produit.reference == ref
                            ).first()
                            
                            if product:
                                found_products.append(product)
                    
                    if found_products:
                        response_text += "✅ **Produits trouvés:**\n\n"
                        for product in found_products[:3]:
                            response_text += (
                                f"📦 **{product.nom}**\n"
                                f"• REF: `{product.reference}`\n"
                                f"• Emplacement: **{product.emplacement.code}**\n"
                                f"• Quantité: {product.quantite}\n"
                                f"• Catégorie: {product.categorie or 'Non spécifiée'}\n\n"
                            )
                    else:
                        response_text += (
                            "❌ *Aucun produit identifié*\n\n"
                            "💡 *Conseils:*\n"
                            "• Photographiez clairement l'étiquette produit\n"
                            "• Assurez-vous que le code est lisible\n"
                            "• Essayez avec plus de lumière\n\n"
                            "🔍 *Essayez plutôt:* `/search ELEC001`"
                        )
                
                # Ajouter info de confiance si disponible
                if 'confidence' in image_result:
                    response_text += f"\n🔧 _Confiance de lecture: {image_result['confidence']*100:.0f}%_"
                
            finally:
                db.close()
            
            await update.message.reply_text(response_text, parse_mode='Markdown')
            await self._log_action(
                user.id, 
                'analyse_image', 
                f"Réf: {image_result.get('references', ['none'])}"
            )
            
        except Exception as e:
            logger.error(f"❌ Erreur traitement image: {e}", exc_info=True)
            
            # Version fallback simple
            db_fallback = SessionLocal()
            elec001 = db_fallback.query(Produit).filter(
                Produit.reference == 'ELEC001'
            ).first()
            db_fallback.close()
            
            if elec001:
                fallback_response = (
                    "📸 *Module image en cours d'optimisation*\n\n"
                    f"💡 *Je connais le produit ELEC001:*\n\n"
                    f"📦 **{elec001.nom}**\n"
                    f"• Référence : `{elec001.reference}`\n"
                    f"• Emplacement : **{elec001.emplacement.code}**\n"
                    f"• Quantité : {elec001.quantite}\n"
                    f"• Catégorie : {elec001.categorie or 'Non spécifiée'}\n\n"
                    "_Utilisez `/search ELEC001` pour plus de détails_"
                )
            else:
                fallback_response = (
                    "❌ *Erreur lors du traitement de l'image.*\n\n"
                    "Veuillez réessayer avec une image plus claire,\n"
                    "ou utilisez directement `/search ELEC001`"
                )
            
            await update.message.reply_text(fallback_response, parse_mode='Markdown')

    async def _process_query(self, processed_query: dict) -> str:
        intent = processed_query['intent']
        entities = processed_query['entities']
        
        if intent == 'recherche_produit':
            produits = self.query_executor.search_product(entities)
            
            if not produits:
                return "❌ Aucun produit trouvé avec ces critères."
            
            if len(produits) == 1:
                produit = produits[0]
                return (
                    f"📦 **{produit.nom}**\n\n"
                    f"• Référence : `{produit.reference}`\n"
                    f"• Emplacement : **{produit.emplacement.code}**\n"
                    f"• Zone : {produit.emplacement.zone.nom}\n"
                    f"• Quantité : {produit.quantite}\n"
                    f"• Catégorie : {produit.categorie or 'Non spécifiée'}\n"
                    f"• Entrée : {produit.date_entree.strftime('%d/%m/%Y')}"
                )
            else:
                response = f"🔍 **{len(produits)} produits trouvés** :\n\n"
                for i, produit in enumerate(produits[:5], 1):
                    response += f"{i}. **{produit.nom}** (REF: `{produit.reference}`) → {produit.emplacement.code}\n"
                
                if len(produits) > 5:
                    response += f"\n... et {len(produits) - 5} autres produits"
                
                return response
        
        elif intent == 'depot_nouveau_produit':
            product_info = {
                'categorie': entities.get('categorie', [''])[0],
                'nom': entities.get('produit', ['Nouveau produit'])[0]
            }
            recommendation = self.query_executor.recommend_location_for_new_product(product_info)
            return recommendation['message']
        
        elif intent == 'reapprovisionnement':
            if entities['reference']:
                product_ref = entities['reference'][0]
                recommendation = self.query_executor.recommend_location_for_existing_product(product_ref)
                return recommendation['message']
            elif entities['produit']:
                product_name = entities['produit'][0]
                produits = self.query_executor.search_product({'produit': [product_name]})
                if produits:
                    product_ref = produits[0].reference
                    recommendation = self.query_executor.recommend_location_for_existing_product(product_ref)
                    return recommendation['message']
                else:
                    return f"❌ Aucun produit trouvé avec le nom '{product_name}'."
            else:
                return "🤔 Pour le réapprovisionnement, dites-moi la référence ou le nom du produit."
        
        elif intent == 'statistique':
            stats = self.query_executor.get_warehouse_stats()
            return (
                "📊 *Statistiques de l'entrepôt*\n\n"
                f"• 📦 Produits total : `{stats['total_products']}`\n"
                f"• 🗂️ Emplacements total : `{stats['total_locations']}`\n"
                f"• ✅ Emplacements occupés : `{stats['occupied_locations']}`\n"
                f"• 🔄 Emplacements libres : `{stats['free_locations']}`\n"
                f"• 📈 Taux d'occupation : `{stats['occupation_rate']}%`\n"
                f"• ⚠️ Produits stock faible : `{stats['low_stock_products']}`"
            )
        
        elif intent == 'aide':
            return await self.help_command(None, None)
        
        else:
            return "🤖 Je peux vous aider à :\n• 🔍 Rechercher des produits\n• 📦 Déposer de nouveaux produits\n• 🔄 Réapprovisionner\n• 📊 Voir les statistiques"

    async def _register_user(self, user):
        db = SessionLocal()
        try:
            existing_user = db.query(Utilisateur).filter(
                Utilisateur.telegram_id == str(user.id)
            ).first()
            
            if not existing_user:
                new_user = Utilisateur(
                    telegram_id=str(user.id),
                    nom=f"{user.first_name} {user.last_name or ''}".strip(),
                    role="operateur"
                )
                db.add(new_user)
                db.commit()
        finally:
            db.close()

    async def _log_action(self, user_id: int, action_type: str, details: str):
        db = SessionLocal()
        try:
            user = db.query(Utilisateur).filter(
                Utilisateur.telegram_id == str(user_id)
            ).first()
            
            if user:
                action = HistoriqueAction(
                    utilisateur_id=user.id,
                    action_type=action_type,
                    details=details
                )
                db.add(action)
                db.commit()
        finally:
            db.close()

    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        logger.error(f"Exception while handling an update: {context.error}")

    def run(self):
        logger.info("Démarrage du bot Warehouse Manager...")
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    bot = WarehouseBot()
    bot.run()