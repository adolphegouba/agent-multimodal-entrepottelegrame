import cv2
import pytesseract
import numpy as np
from PIL import Image
import io
import re
from typing import Dict, List, Tuple
import os
import logging

logger = logging.getLogger(__name__)

class ImageProcessor:
    def __init__(self):
        self._setup_tesseract()
        logger.info("✅ ImageProcessor initialisé")
    
    def _setup_tesseract(self):
        """Configure Tesseract OCR - VERSION CORRIGÉE"""
        try:
            logger.info("🔧 Configuration Tesseract...")
            
            # D'abord, vérifier si pytesseract trouve tesseract
            try:
                # Test simple
                pytesseract.get_tesseract_version()
                logger.info("✅ Tesseract déjà configuré")
                return
            except:
                pass
            
            # Si on est sur Windows
            if os.name == 'nt':
                # Essayer plusieurs chemins possibles
                possible_paths = [
                    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
                    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
                    r'C:\Tesseract-OCR\tesseract.exe',
                    os.path.join(os.environ.get('ProgramFiles', ''), 'Tesseract-OCR', 'tesseract.exe'),
                    os.path.join(os.environ.get('ProgramFiles(x86)', ''), 'Tesseract-OCR', 'tesseract.exe'),
                ]
                
                for path in possible_paths:
                    if os.path.exists(path):
                        pytesseract.pytesseract.tesseract_cmd = path
                        logger.info(f"✅ Tesseract trouvé: {path}")
                        
                        # Tester la configuration
                        try:
                            version = pytesseract.get_tesseract_version()
                            logger.info(f"✅ Version Tesseract: {version}")
                            return
                        except:
                            continue
                
                # Si aucun chemin ne fonctionne, essayer de trouver avec os.system
                logger.warning("⚠️ Tesseract non trouvé dans les chemins standards")
                logger.info("ℹ️ Essai de détection automatique...")
                
            # Pour Linux/Mac
            else:
                logger.info("ℹ️ OS non-Windows, utilisation chemin par défaut")
                
            # Test final
            try:
                pytesseract.get_tesseract_version()
                logger.info("✅ Tesseract fonctionne!")
            except Exception as e:
                logger.error(f"❌ Tesseract non configuré: {e}")
                logger.error("📋 Installez Tesseract:")
                logger.error("Windows: https://github.com/UB-Mannheim/tesseract/wiki")
                logger.error("Linux: sudo apt-get install tesseract-ocr")
                logger.error("Mac: brew install tesseract")
                
        except Exception as e:
            logger.error(f"❌ Erreur configuration Tesseract: {e}")
    
    def correct_ocr_errors(self, text: str) -> str:
        """Corrige les erreurs courantes de l'OCR"""
        if not text:
            return text
        
        # Remplacements courants OCR
        replacements = {
            'O': '0',  # Lettre O -> chiffre 0
            'o': '0',  # Lettre o -> chiffre 0
            'I': '1',  # Lettre I -> chiffre 1
            'i': '1',  # Lettre i -> chiffre 1
            'l': '1',  # Lettre l -> chiffre 1
            'S': '5',  # Lettre S -> chiffre 5
            's': '5',  # Lettre s -> chiffre 5
            'B': '8',  # Lettre B -> chiffre 8
            'Z': '2',  # Lettre Z -> chiffre 2
            'G': '6',  # Lettre G -> chiffre 6
            'g': '9',  # Lettre g -> chiffre 9
            'OO': '00',  # Double O -> double 0
            'II': '11',  # Double I -> double 1
            'oo': '00',  # Double o -> double 0
            'ii': '11',  # Double i -> double 1
        }
        
        corrected = text.upper()
        
        # Appliquer les remplacements
        for wrong, right in replacements.items():
            corrected = corrected.replace(wrong.upper(), right)
        
        # Corrections spécifiques pour références courantes
        specific_corrections = [
            (r'ELEC0[O0]{2,}', 'ELEC001'),
            (r'ELEC[O0]+1', 'ELEC001'),
            (r'TECH0[O0]{2,}', 'TECH001'),
            (r'TECH[O0]+1', 'TECH001'),
            (r'MEC0[O0]{2,}', 'MEC001'),
            (r'MEC[O0]+1', 'MEC001'),
            (r'PROD0[O0]{2,}', 'PROD001'),
            (r'PROD[O0]+1', 'PROD001'),
        ]
        
        for pattern, replacement in specific_corrections:
            corrected = re.sub(pattern, replacement, corrected, flags=re.IGNORECASE)
        
        # Supprimer les espaces multiples
        corrected = re.sub(r'\s+', ' ', corrected).strip()
        
        return corrected
    
    def preprocess_image(self, image_cv: np.ndarray) -> List[np.ndarray]:
        """Prétraitement d'image SIMPLIFIÉ et plus robuste"""
        try:
            # Convertir en gris
            gray = cv2.cvtColor(image_cv, cv2.COLOR_BGR2GRAY)
            
            processed_images = []
            
            # 1. Image grise originale (souvent la meilleure)
            processed_images.append(gray)
            
            # 2. Dénuiser légèrement
            denoised = cv2.medianBlur(gray, 3)
            processed_images.append(denoised)
            
            # 3. Seuillage adaptatif (bon pour texte sur fond variable)
            try:
                thresh_adaptive = cv2.adaptiveThreshold(
                    denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                    cv2.THRESH_BINARY, 11, 2
                )
                processed_images.append(thresh_adaptive)
            except:
                pass
            
            # 4. Seuillage Otsu (automatique)
            try:
                _, thresh_otsu = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                processed_images.append(thresh_otsu)
            except:
                pass
            
            # 5. Amélioration du contraste
            try:
                clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
                clahe_img = clahe.apply(gray)
                processed_images.append(clahe_img)
            except:
                pass
            
            # 6. Inversion pour texte clair sur fond sombre
            try:
                inverted = cv2.bitwise_not(gray)
                processed_images.append(inverted)
            except:
                pass
            
            logger.info(f"🖼️ {len(processed_images)} images prétraitées générées")
            return processed_images
            
        except Exception as e:
            logger.error(f"❌ Erreur prétraitement: {e}")
            # Retourner au moins l'image originale en gris
            return [cv2.cvtColor(image_cv, cv2.COLOR_BGR2GRAY)]
    
    def extract_text_from_image(self, image_data: bytes) -> str:
        """Extraction texte SIMPLIFIÉE"""
        try:
            # Ouvrir l'image
            image = Image.open(io.BytesIO(image_data))
            image_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            logger.info(f"📊 Image chargée: {image_cv.shape[1]}x{image_cv.shape[0]}")
            
            # Vérifier la taille de l'image
            if image_cv.shape[0] < 50 or image_cv.shape[1] < 50:
                logger.warning("⚠️ Image trop petite pour OCR")
            
            # Prétraitement
            processed_images = self.preprocess_image(image_cv)
            
            all_texts = []
            
            # Configurations OCR simples
            configs = [
                '--oem 3 --psm 6 -l eng',      # Anglais seulement d'abord
                '--oem 3 --psm 3 -l eng',
                '--oem 3 --psm 6 -l fra',      # Français
                '--oem 3 --psm 6 -l fra+eng',  # Les deux
                '--oem 3 --psm 11 -l eng',     # Bloc de texte
                '--oem 3 --psm 4 -l eng',      # Colonne unique
            ]
            
            for config in configs:
                for idx, img in enumerate(processed_images[:3]):  # Tester seulement 3 premières images
                    try:
                        text = pytesseract.image_to_string(img, config=config)
                        if text and text.strip():
                            clean_text = text.strip()
                            if clean_text not in all_texts:
                                all_texts.append(clean_text)
                                logger.info(f"✅ Texte trouvé (config {config[:15]}, img {idx}): {len(clean_text)} chars")
                    except Exception as e:
                        logger.debug(f"⚠️ OCR config {config} échoué: {str(e)[:50]}")
                        continue
            
            # Combiner tous les textes
            if all_texts:
                # Prendre le texte le plus long (généralement le plus complet)
                all_texts.sort(key=len, reverse=True)
                combined = all_texts[0]
                
                # Ajouter des parties uniques des autres textes
                for text in all_texts[1:]:
                    if text not in combined and len(text) > 10:
                        combined += " " + text
                
                logger.info(f"📝 Texte extrait: {len(combined)} caractères")
                return combined
            else:
                logger.warning("ℹ️ Aucun texte extrait")
                return ""
                
        except Exception as e:
            logger.error(f"❌ Erreur extraction texte: {e}")
            return ""
    
    def detect_barcodes(self, image_data: bytes) -> List[str]:
        """Détection codes-barres SIMPLIFIÉE"""
        barcodes = []
        
        try:
            image = Image.open(io.BytesIO(image_data))
            image_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            logger.info(f"🔍 Recherche codes-barres dans image {image_cv.shape[1]}x{image_cv.shape[0]}")
            
            # Détecteur OpenCV
            detector = cv2.barcode_BarcodeDetector()
            
            # Essayer plusieurs versions de l'image
            image_versions = [
                ("Original", image_cv),
                ("Gris", cv2.cvtColor(image_cv, cv2.COLOR_BGR2GRAY)),
                ("Contraste", cv2.convertScaleAbs(image_cv, alpha=1.5, beta=0)),
            ]
            
            for version_name, img in image_versions:
                try:
                    ok, decoded_info, _, _ = detector.detectAndDecode(img)
                    
                    if ok and decoded_info:
                        for info in decoded_info:
                            if info and info.strip():
                                clean_info = info.strip()
                                # Validation basique
                                if self._validate_barcode_format(clean_info):
                                    if clean_info not in barcodes:
                                        barcodes.append(clean_info)
                                        logger.info(f"✅ Code-barres ({version_name}): {clean_info}")
                except Exception as e:
                    logger.debug(f"⚠️ Détection {version_name} échouée: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"❌ Erreur détection codes-barres: {e}")
        
        logger.info(f"📊 {len(barcodes)} codes-barres détectés")
        return barcodes
    
    def _validate_barcode_format(self, barcode: str) -> bool:
        """Validation des codes-barres"""
        if not barcode or len(barcode) < 8 or len(barcode) > 20:
            return False
        
        # Nettoyer
        cleaned = re.sub(r'[^A-Za-z0-9]', '', barcode)
        
        # Doit être principalement numérique pour EAN/UPC
        digit_count = sum(c.isdigit() for c in cleaned)
        if digit_count / len(cleaned) < 0.7 and len(cleaned) > 10:
            return False
        
        # Formats courants
        patterns = [
            r'^\d{13}$',      # EAN-13
            r'^\d{8}$',       # EAN-8
            r'^\d{12}$',      # UPC-A
            r'^\d{14}$',      # GTIN-14
            r'^\d{7,14}$',    # Numérique générique
        ]
        
        return any(re.match(pattern, cleaned) for pattern in patterns)
    
    def extract_product_references(self, text: str) -> List[str]:
        """Extraction références avec correction OCR"""
        references = []
        
        if not text or len(text.strip()) < 3:
            return references
        
        # CORRECTION OCR D'ABORD
        corrected_text = self.correct_ocr_errors(text)
        text_upper = corrected_text.upper()
        
        logger.info(f"🔍 Extraction références depuis: '{text_upper[:50]}...'")
        
        # Patterns améliorés
        patterns = [
            (r'\b([A-Z]{2,4}\d{3,6})\b', "Format standard"),           # ELEC001, ABC1234
            (r'\b([A-Z]{2,4}[0-9]{3,6})\b', "Lettres-chiffres"),        # Avec chiffres
            (r'\b(REF|RÉF|CODE)[\s:]*([A-Z0-9]{4,10})\b', "Avec préfixe"),  # REF: ELEC001
            (r'\b([A-Z]+\d+[A-Z0-9]*)\b', "Mix lettres-chiffres"),          # ABC123DEF
            (r'\b(\d+[A-Z]+\d*)\b', "Chiffres-lettres"),                # 123ABC45
            (r'\b([A-Z0-9]{6,10})\b', "Générique"),                    # Générique
        ]
        
        for pattern, desc in patterns:
            try:
                matches = re.findall(pattern, text_upper)
                for match in matches:
                    if isinstance(match, tuple):
                        # Prendre le dernier groupe non vide
                        for group in reversed(match):
                            if group and len(group) >= 4:
                                ref = group.strip()
                                break
                    else:
                        ref = match.strip()
                    
                    # Validation améliorée
                    if self._validate_reference(ref) and ref not in references:
                        references.append(ref)
                        logger.info(f"✅ Référence ({desc}): {ref}")
                        
            except Exception as e:
                logger.debug(f"⚠️ Pattern {pattern} échoué: {e}")
                continue
        
        # Retirer les doublons
        unique_refs = []
        for ref in references:
            if ref not in unique_refs:
                unique_refs.append(ref)
        
        logger.info(f"🏷️ {len(unique_refs)} références uniques trouvées")
        return unique_refs

    def _validate_reference(self, ref: str) -> bool:
        """Validation améliorée des références"""
        if not ref or len(ref) < 4 or len(ref) > 12:
            return False
        
        # Doit contenir au moins une lettre ET un chiffre
        has_letter = bool(re.search(r'[A-Z]', ref))
        has_digit = bool(re.search(r'\d', ref))
        
        if not (has_letter and has_digit):
            return False
        
        # Ne pas accepter des séquences trop simples
        simple_patterns = [
            r'^\d+$',           # Que des chiffres
            r'^[A-Z]+$',        # Que des lettres
            r'^\d{8}$',         # Date YYYYMMDD
            r'^\d{6}$',         # Date ou heure
            r'^\d{4}$',         # Année
        ]
        
        if any(re.match(pattern, ref) for pattern in simple_patterns):
            return False
        
        # Blacklist de mots communs
        blacklist = ['TEST', 'SAMPLE', 'EXAMPLE', 'PRODUCT', 'IMAGE', 'PHOTO']
        if any(word in ref for word in blacklist):
            return False
        
        # Doit avoir au moins 2 caractères différents
        if len(set(ref)) < 2:
            return False
        
        return True
    
    def process_product_image(self, image_data: bytes) -> Dict:
        """Méthode principale de traitement d'image"""
        logger.info("🔄 Traitement d'image démarré...")
        
        try:
            # Log taille image
            logger.info(f"📦 Taille image: {len(image_data)} bytes")
            
            # Extraction texte
            extracted_text = self.extract_text_from_image(image_data)
            
            # Correction OCR
            corrected_text = self.correct_ocr_errors(extracted_text)
            
            # Détection codes-barres
            barcodes = self.detect_barcodes(image_data)
            
            # Extraction références (avec texte corrigé)
            references = self.extract_product_references(corrected_text)
            
            # AUSSI chercher dans le texte original au cas où
            if extracted_text != corrected_text:
                original_references = self.extract_product_references(extracted_text)
                references = list(set(references + original_references))
            
            # Calcul confiance
            confidence = 0.0
            
            if references:
                confidence = max(confidence, 0.7)
                # Bonus pour plusieurs références
                if len(references) > 1:
                    confidence = min(confidence + 0.1, 0.9)
            
            if barcodes:
                confidence = max(confidence, 0.8)
                if len(barcodes) > 1:
                    confidence = min(confidence + 0.1, 0.95)
            
            if len(extracted_text) > 20:
                confidence = max(confidence, 0.4)
            elif len(extracted_text) > 5:
                confidence = max(confidence, 0.2)
            
            # Debug info
            debug_info = (
                f"📝 Texte original: {len(extracted_text)} chars\n"
                f"📝 Texte corrigé: {len(corrected_text)} chars\n"
                f"📸 Codes-barres: {len(barcodes)}\n"
                f"🏷️ Références: {len(references)}\n"
                f"🎯 Confiance: {confidence:.2f}"
            )
            
            if extracted_text:
                debug_info += f"\n📋 Texte extrait: {extracted_text[:100]}..."
            
            if corrected_text and corrected_text != extracted_text:
                debug_info += f"\n🔧 Texte corrigé: {corrected_text[:100]}..."
            
            result = {
                'extracted_text': extracted_text,
                'corrected_text': corrected_text,
                'barcodes': barcodes,
                'references': references,
                'has_product_info': len(references) > 0 or len(barcodes) > 0,
                'confidence': round(confidence, 2),
                'text_length': len(extracted_text),
                'debug_info': debug_info
            }
            
            logger.info(f"✅ Traitement terminé: {result['has_product_info']} (confiance: {result['confidence']})")
            return result
            
        except Exception as e:
            logger.error(f"❌ Erreur dans process_product_image: {e}", exc_info=True)
            # Retourner un résultat d'erreur
            return {
                'extracted_text': '',
                'corrected_text': '',
                'barcodes': [],
                'references': [],
                'has_product_info': False,
                'confidence': 0.0,
                'text_length': 0,
                'debug_info': f"Erreur: {str(e)}",
                'error': str(e)
            }