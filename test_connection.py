from database.models import SessionLocal, engine
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_mysql_connection():
    try:
        with engine.connect() as connection:
            result = connection.execute("SELECT VERSION()")
            version = result.fetchone()[0]
            logger.info(f"✅ Connecté à MySQL - Version: {version}")
        
        db = SessionLocal()
        try:
            result = db.execute("SELECT DATABASE()")
            db_name = result.fetchone()[0]
            logger.info(f"✅ Base de données active: {db_name}")
            
            result = db.execute("SHOW TABLES")
            tables = [row[0] for row in result.fetchall()]
            logger.info(f"✅ Tables dans la base: {tables}")
            
        finally:
            db.close()
            
        logger.info("🎉 Tous les tests MySQL sont passés avec succès!")
        
    except Exception as e:
        logger.error(f"❌ Erreur de connexion MySQL: {e}")
        logger.error("Vérifiez:")
        logger.error("1. Que WampServer est démarré (icône VERTE)")
        logger.error("2. Que MySQL est running dans WampServer")
        logger.error("3. Que la base 'entrepot_db' existe dans phpMyAdmin")

if __name__ == '__main__':
    test_mysql_connection()
    