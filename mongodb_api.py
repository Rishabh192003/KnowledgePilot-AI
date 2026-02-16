
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError, ConfigurationError
from bson import ObjectId
from llm_service_v2 import call_gemini
from dotenv import load_dotenv
import os
import logging
import re

# === Logging Config ===
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

# === Flask App Init ===
load_dotenv()

# === Load Environment Variables ===
MONGO_URI = os.getenv("MONGO_URI")
DATABASE_NAME = os.getenv("DATABASE_NAME")
COLLECTION_NAME = os.getenv("COLLECTION_NAME")

if not MONGO_URI:
    logging.critical("MONGO_URI not found in environment variables")
    exit(1)

if not DATABASE_NAME:
    logging.critical("DATABASE_NAME not found in environment variables")
    exit(1)

if not COLLECTION_NAME:
    logging.critical("COLLECTION_NAME not found in environment variables")
    exit(1)

logging.info(f"Connecting to MongoDB at: {MONGO_URI}")

# === MongoDB Setup ===
try:
    client = MongoClient(
        MONGO_URI,
        tlsAllowInvalidCertificates=True,
        serverSelectionTimeoutMS=5000
    )
    client.admin.command("ping")
    logging.info("MongoDB connection successful.")

    db = client[DATABASE_NAME]
    collection = db[COLLECTION_NAME]

    try:
        sample = collection.find_one()
        if sample:
            logging.info(f"Sample document from collection: {sample.get('_id', 'unknown')}")
        else:
            logging.warning("No documents found in collection.")
    except Exception as e:
        logging.warning(f"Error fetching sample document: {e}")

except (ServerSelectionTimeoutError, ConfigurationError, Exception) as e:
    logging.critical(f"MongoDB connection failed: {e}")
    exit(1)


# === Helper Functions ===

def get_article_by_title(title: str):
    """
    Fetch article from MongoDB by title (case-insensitive, partial match)
    
    Args:
        title: Article title or partial title to search for
        
    Returns:
        Article document or None if not found
    """
    try:
        logging.info(f"Searching for article with title: '{title}'")
        
        # Try exact match first (case-insensitive)
        article = collection.find_one(
            {"title": {"$regex": f"^{re.escape(title)}$", "$options": "i"}}
        )
        
        if article:
            logging.info(f"Found article with exact title match: {article.get('title')}")
            return article
        
        # Try partial match (case-insensitive)
        article = collection.find_one(
            {"title": {"$regex": re.escape(title), "$options": "i"}}
        )
        
        if article:
            logging.info(f"Found article with partial title match: {article.get('title')}")
            return article
        
        logging.warning(f"No article found with title containing: '{title}'")
        return None
        
    except Exception as e:
        logging.error(f"Error searching by title: {e}")
        return None


def get_article_by_id(article_id: str):
    """
    Fetch article from MongoDB using:
    - MongoDB ObjectId
    - Numeric index (1, 2, 3...)
    - Article title (exact or partial match)
    
    Args:
        article_id: Can be ObjectId, numeric index, or article title
        
    Returns:
        Article document or None if not found
    """
    try:
        logging.info(f"Looking up article: {article_id}")
        
        # Strategy 1: Try as MongoDB ObjectId (24-char hex)
        if len(article_id) == 24 and all(c in '0123456789abcdef' for c in article_id.lower()):
            try:
                article = collection.find_one({"_id": ObjectId(article_id)})
                if article:
                    logging.info("Article found by ObjectId")
                    return article
            except Exception:
                pass
        
        # Strategy 2: Try as numeric index (1, 2, 3...)
        if article_id.isdigit():
            try:
                articles = list(collection.find())
                idx = int(article_id) - 1
                if 0 <= idx < len(articles):
                    logging.info(f"Article found by index: {idx + 1}")
                    return articles[idx]
            except Exception as e:
                logging.warning(f"Error fetching by index: {e}")
        
        # Strategy 3: Try as article title
        article = get_article_by_title(article_id)
        if article:
            return article
        
        logging.warning(f"Article not found: {article_id}")
        return None
        
    except Exception as e:
        logging.error(f"Error in get_article_by_id: {e}")
        return None


def list_all_articles():
    """
    Get list of all article titles and IDs for debugging
    
    Returns:
        List of dicts with article metadata
    """
    try:
        articles = collection.find({}, {"_id": 1, "title": 1})
        article_list = []
        
        for i, article in enumerate(articles, 1):
            article_list.append({
                "index": i,
                "objectid": str(article.get("_id", "")),
                "title": article.get("title", "Untitled")
            })
        
        return article_list
    except Exception as e:
        logging.error(f"Error listing articles: {e}")
        return []