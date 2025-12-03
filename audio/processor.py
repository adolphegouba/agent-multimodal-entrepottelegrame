import speech_recognition as sr
from gtts import gTTS
import io
import os
import tempfile
import whisper
from typing import Optional

class AudioProcessor:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.whisper_model = self._load_whisper_model()
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
    
    def _load_whisper_model(self):
        try:
            print("📥 Chargement du modèle Whisper...")
            return whisper.load_model("base")
        except Exception as e:
            print(f"❌ Erreur chargement Whisper: {e}")
            return None
    
    def speech_to_text(self, audio_data: bytes) -> str:
        try:
            if self.whisper_model:
                with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                    temp_file.write(audio_data)
                    temp_file.flush()
                    
                    result = self.whisper_model.transcribe(temp_file.name, language="fr")
                    os.unlink(temp_file.name)
                    
                    if result["text"].strip():
                        return result["text"].strip()
            
            audio_file = sr.AudioFile(io.BytesIO(audio_data))
            with audio_file as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.record(source)
            
            return self.recognizer.recognize_google(audio, language="fr-FR")
            
        except sr.UnknownValueError:
            return "❌ Je n'ai pas pu comprendre l'audio. Pouvez-vous répéter ?"
        except sr.RequestError as e:
            return f"❌ Erreur service reconnaissance vocale: {e}"
        except Exception as e:
            return f"❌ Erreur traitement audio: {e}"
    
    def text_to_speech(self, text: str, lang: str = 'fr') -> Optional[bytes]:
        try:
            if len(text) > 500:
                text = text[:500] + "..."
            
            tts = gTTS(text=text, lang=lang, slow=False)
            audio_buffer = io.BytesIO()
            tts.write_to_fp(audio_buffer)
            audio_buffer.seek(0)
            return audio_buffer.getvalue()
        except Exception as e:
            print(f"❌ Erreur synthèse vocale: {e}")
            return None

class VoiceResponseGenerator:
    def __init__(self):
        self.audio_processor = AudioProcessor()
    
    def generate_product_response(self, products: list) -> str:
        if not products:
            return "Aucun produit trouvé avec ces critères de recherche."
        
        if len(products) == 1:
            product = products[0]
            return (f"Produit {product.nom}, "
                   f"référence {product.reference}, "
                   f"emplacement {product.emplacement.code}, "
                   f"quantité {product.quantite} unités.")
        
        response = f"J'ai trouvé {len(products)} produits correspondants. "
        for i, product in enumerate(products[:3], 1):
            response += f"{i}. {product.nom} en {product.emplacement.code}. "
        
        if len(products) > 3:
            response += f"Et {len(products) - 3} autres produits."
        
        return response
    
    def generate_stats_response(self, stats: dict) -> str:
        if not stats:
            return "Impossible de récupérer les statistiques de l'entrepôt."
        
        return (f"L'entrepôt contient {stats['total_products']} produits, "
               f"répartis sur {stats['total_locations']} emplacements. "
               f"{stats['occupied_locations']} emplacements sont occupés, "
               f"et {stats['free_locations']} sont libres. "
               f"Taux d'occupation de {stats['occupation_rate']} pourcent.")