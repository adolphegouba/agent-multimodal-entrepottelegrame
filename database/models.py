from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from datetime import datetime
import os
from dotenv import load_dotenv
from sqlalchemy.engine.url import make_url

load_dotenv()

Base = declarative_base()

class Utilisateur(Base):
    __tablename__ = 'utilisateurs'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(String(50), unique=True, nullable=False)
    nom = Column(String(100), nullable=False)
    role = Column(String(50), nullable=False, default='operateur')
    date_creation = Column(DateTime, default=datetime.utcnow)
    actif = Column(Boolean, default=True)
    
    actions = relationship("HistoriqueAction", back_populates="utilisateur")

class Zone(Base):
    __tablename__ = 'zones'
    
    id = Column(Integer, primary_key=True)
    nom = Column(String(50), nullable=False)
    description = Column(Text)
    capacite_max = Column(Integer, default=100)
    temperature_controlee = Column(Boolean, default=False)
    
    emplacements = relationship("Emplacement", back_populates="zone")

class Emplacement(Base):
    __tablename__ = 'emplacements'
    
    id = Column(Integer, primary_key=True)
    code = Column(String(20), unique=True, nullable=False)
    zone_id = Column(Integer, ForeignKey('zones.id'))
    capacite = Column(Integer, default=50)
    occupe = Column(Integer, default=0)
    x_coord = Column(Float)
    y_coord = Column(Float)
    statut = Column(String(20), default='libre')
    
    zone = relationship("Zone", back_populates="emplacements")
    produits = relationship("Produit", back_populates="emplacement")

class Produit(Base):
    __tablename__ = 'produits'
    
    id = Column(Integer, primary_key=True)
    reference = Column(String(50), unique=True, nullable=False)
    nom = Column(String(200), nullable=False)
    description = Column(Text)
    categorie = Column(String(100))
    quantite = Column(Integer, default=0)
    quantite_min = Column(Integer, default=5)
    emplacement_id = Column(Integer, ForeignKey('emplacements.id'))
    date_entree = Column(DateTime, default=datetime.utcnow)
    date_modification = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    emplacement = relationship("Emplacement", back_populates="produits")

class HistoriqueAction(Base):
    __tablename__ = 'historique_actions'
    
    id = Column(Integer, primary_key=True)
    utilisateur_id = Column(Integer, ForeignKey('utilisateurs.id'))
    action_type = Column(String(50), nullable=False)
    details = Column(Text)
    date_action = Column(DateTime, default=datetime.utcnow)
    resultat = Column(String(20), default='succes')
    
    utilisateur = relationship("Utilisateur", back_populates="actions")

DATABASE_URL = os.getenv('DATABASE_URL', 'mysql+pymysql://root:@localhost:3306/entrepot_db')
engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=3600)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()