from database.models import init_db, SessionLocal, Zone, Emplacement, Produit, Utilisateur
from datetime import datetime
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('setup.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

def setup_sample_data():
    try:
        logger.info("🔄 Début de l'initialisation de la base de données...")
        
        init_db()
        logger.info("✅ Structure de la base créée")
        
        db = SessionLocal()
        
        existing_zones = db.query(Zone).count()
        if existing_zones > 0:
            logger.info("⚠️  La base contient déjà des données - Reset...")
            db.query(Produit).delete()
            db.query(Emplacement).delete()
            db.query(Zone).delete()
            db.query(Utilisateur).delete()
            db.commit()
            logger.info("✅ Anciennes données supprimées")
        
        zones = [
            Zone(nom="Zone A", description="Produits électroniques et high-tech", capacite_max=100, temperature_controlee=True),
            Zone(nom="Zone B", description="Électroménager et produits ménagers", capacite_max=150, temperature_controlee=False),
            Zone(nom="Zone C", description="Produits alimentaires et consommables", capacite_max=200, temperature_controlee=True),
            Zone(nom="Zone D", description="Produits fragiles et luxe", capacite_max=80, temperature_controlee=False),
        ]
        
        for zone in zones:
            db.add(zone)
        db.commit()
        logger.info("✅ 4 zones créées")
        
        emplacements = []
        zone_codes = ['A', 'B', 'C', 'D']
        
        for zone_index, zone in enumerate(zones):
            for rack in range(1, 4):
                for level in range(1, 4):
                    for position in range(1, 6):
                        code = f"{zone_codes[zone_index]}-{rack:02d}-{level}-{position:02d}"
                        emplacement = Emplacement(
                            code=code,
                            zone_id=zone.id,
                            capacite=100,
                            occupe=0,
                            x_coord=rack * 10.0,
                            y_coord=level * 5.0,
                            statut='libre'
                        )
                        emplacements.append(emplacement)
                        db.add(emplacement)
        
        db.commit()
        logger.info(f"✅ {len(emplacements)} emplacements créés")
        
        produits = [
            Produit(
                reference="ELEC001",
                nom="Smartphone Samsung Galaxy S23",
                description="Smartphone Android 128GB, 8GB RAM, écran 6.1\"",
                categorie="Électronique",
                quantite=50,
                quantite_min=5,
                emplacement_id=emplacements[0].id
            ),
            Produit(
                reference="ELEC002",
                nom="Casque Audio Sony WH-1000XM4",
                description="Casque sans fil Bluetooth, réduction de bruit active",
                categorie="Électronique",
                quantite=25,
                quantite_min=3,
                emplacement_id=emplacements[1].id
            ),
            Produit(
                reference="ELEC003",
                nom="Tablette iPad Air 5",
                description="Tablette Apple 10.9 pouces, 64GB, M1 Chip",
                categorie="Électronique",
                quantite=15,
                quantite_min=2,
                emplacement_id=emplacements[2].id
            ),
            Produit(
                reference="MEN001",
                nom="Aspirateur Dyson V11",
                description="Aspirateur balai sans fil, autonomie 60min, tête laser",
                categorie="Électroménager",
                quantite=30,
                quantite_min=4,
                emplacement_id=emplacements[15].id
            ),
            Produit(
                reference="MEN002",
                nom="Machine à café Nespresso Vertuo",
                description="Machine à capsules, système Centrifusion, 4 tailles",
                categorie="Électroménager",
                quantite=40,
                quantite_min=6,
                emplacement_id=emplacements[16].id
            ),
            Produit(
                reference="ALIM001",
                nom="Café en grains Bio Brésil",
                description="Paquet de 1kg, torréfaction moyenne, arabica",
                categorie="Alimentation",
                quantite=100,
                quantite_min=20,
                emplacement_id=emplacements[30].id
            ),
            Produit(
                reference="ALIM002",
                nom="Thé vert Matcha Premium",
                description="Sachet de 100g, qualité cérémonie, origine Japon",
                categorie="Alimentation",
                quantite=75,
                quantite_min=15,
                emplacement_id=emplacements[31].id
            ),
            Produit(
                reference="FRAG001",
                nom="Vase en Cristal Lalique",
                description="Vase décoratif hauteur 30cm, pièce unique",
                categorie="Décoration",
                quantite=5,
                quantite_min=1,
                emplacement_id=emplacements[45].id
            ),
        ]
        
        for produit in produits:
            db.add(produit)
        
        for produit in produits:
            emplacement = db.query(Emplacement).filter(Emplacement.id == produit.emplacement_id).first()
            if emplacement:
                emplacement.occupe = produit.quantite
                emplacement.statut = 'occupe'
        
        admin_user = Utilisateur(
            telegram_id="123456789",
            nom="Admin Warehouse",
            role="admin"
        )
        db.add(admin_user)
        
        db.commit()
        logger.info("✅ Produits et utilisateurs créés")
        
        total_produits = db.query(Produit).count()
        total_emplacements = db.query(Emplacement).count()
        emplacements_occupes = db.query(Emplacement).filter(Emplacement.statut == 'occupe').count()
        total_zones = db.query(Zone).count()
        
        print("\n" + "="*50)
        print("🎉 BASE DE DONNÉES INITIALISÉE AVEC SUCCÈS!")
        print("="*50)
        print(f"📊 RÉSUMÉ DES DONNÉES CRÉÉES:")
        print(f"   🏷️  Zones : {total_zones}")
        print(f"   📍 Emplacements : {total_emplacements}")
        print(f"   📦 Produits : {total_produits}")
        print(f"   👤 Utilisateurs : 1")
        print(f"   ✅ Emplacements occupés : {emplacements_occupes}")
        print(f"   🔄 Taux d'occupation : {(emplacements_occupes/total_emplacements*100):.1f}%")
        print("\n📋 EXEMPLES DE RÉFÉRENCES POUR TESTS:")
        print("   • ELEC001 - Smartphone Samsung")
        print("   • MEN001 - Aspirateur Dyson") 
        print("   • ALIM001 - Café en grains")
        print("   • FRAG001 - Vase en cristal")
        print("="*50)
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de l'initialisation: {e}")
        print(f"❌ ERREUR: {e}")
        raise
    finally:
        db.close()

if __name__ == '__main__':
    setup_sample_data()