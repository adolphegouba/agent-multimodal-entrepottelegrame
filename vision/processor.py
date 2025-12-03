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
        """Configure Tesseract OCR"""
        try:
            # Test simple
            pytesseract.get_tesseract_version()
            logger.info("✅ Tesseract déjà configuré")
        except:
            # Windows
            if os.name == 'nt':
                paths = [
                    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
                    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
                ]
                for path in paths:
                    if os.path.exists(path):
                        pytesseract.pytesseract.tesseract_cmd = path
                        logger.info(f"✅ Tesseract trouvé: {path}")
                        return
                logger.warning("⚠️ Tesseract non trouvé")
    
    def correct_ocr_errors(self, text: str) -> str:
        """Corrige les erreurs OCR"""
        if not text:
            return text
        
        corrected = text.upper()
        
        # Remplacements de base
        replacements = {
            'O': '0', 'I': '1', 'L': '1', '|': '1',
            'S': '5', 'B': '8', 'Z': '2',
        }
        
        for wrong, right in replacements.items():
            corrected = corrected.replace(wrong, right)
        
        # Correction spécifique ELEC
        corrected = re.sub(r'E[1|L]EC0{2,}1', 'ELEC001', corrected)
        corrected = re.sub(r'E[1|L]EC0+1', 'ELEC001', corrected)
        corrected = re.sub(r'ELEC[O0]+1', 'ELEC001', corrected)
        
        return corrected.strip()
    
    def extract_text_simple(self, image_data: bytes) -> str:
        """Extrait le texte simplement"""
        try:
            image = Image.open(io.BytesIO(image_data))
            
            # Convertir en numpy array
            img_array = np.array(image)
            
            # Convertir en gris si couleur
            if len(img_array.shape) == 3:
                gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
            else:
                gray = img_array
            
            # OCR simple
            text = pytesseract.image_to_string(gray, config='--psm 6 --oem 3')
            
            return text.strip()
        except Exception as e:
            logger.error(f"Erreur OCR: {e}")
            return ""
    
    def extract_product_references(self, text: str) -> List[str]:
        """Extrait les références produit"""
        if not text:
            return []
        
        # Correction OCR
        corrected = self.correct_ocr_errors(text)
        
        references = []
        
        # Patterns pour références
        patterns = [
            r'\b([A-Z]{3,4}\d{3})\b',  # ELEC001, TECH123
            r'\b([A-Z0-9]{6,8})\b',    # Générique
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, corrected)
            for match in matches:
                # Validation simple
                if (len(match) >= 6 and 
                    any(c.isalpha() for c in match) and 
                    any(c.isdigit() for c in match)):
                    if match not in references:
                        references.append(match)
        
        # Correction manuelle pour ELEC
        final_refs = []
        for ref in references:
            if ref.startswith('E') and '1EC' in ref:
                corrected_ref = ref.replace('1EC', 'LEC')
                final_refs.append(corrected_ref)
            elif ref.startswith('E') and '|EC' in ref:
                corrected_ref = ref.replace('|EC', 'LEC')
                final_refs.append(corrected_ref)
            else:
                final_refs.append(ref)
        
        return list(set(final_refs))
    
    def process_product_image(self, image_data: bytes) -> Dict:
        """Traite une image de produit"""
        try:
            # Extraire texte
            extracted_text = self.extract_text_simple(image_data)
            
            # Extraire références
            references = self.extract_product_references(extracted_text)
            
            # Vérifier si ELEC001 est détecté avec erreurs
            corrected_refs = []
            for ref in references:
                if ref in ['E1EC001', 'E|EC001', 'ELEC0O1']:
                    corrected_refs.append('ELEC001')
                else:
                    corrected_refs.append(ref)
            
            # Calcul confiance
            has_info = len(corrected_refs) > 0
            confidence = 0.7 if has_info else 0.0
            
            return {
                'extracted_text': extracted_text,
                'corrected_text': extracted_text,
                'barcodes': [],
                'references': corrected_refs,
                'has_product_info': has_info,
                'confidence': confidence,
                'text_length': len(extracted_text),
                'debug_info': f"Texte: {extracted_text[:50]}..."
            }
            
        except Exception as e:
            logger.error(f"Erreur traitement image: {e}")
            return {
                'extracted_text': '',
                'corrected_text': '',
                'barcodes': [],
                'references': [],
                'has_product_info': False,
                'confidence': 0.0,
                'text_length': 0,
                'debug_info': f"Erreur: {str(e)}"
            }