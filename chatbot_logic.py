import re
from mongodb_api import get_article_by_id
from llm_service_v2 import call_gemini


class ArticleWriterModule:
    """Manages the multi-step process of writing an article."""
    def __init__(self):
        self.stage = "idle"
        self.context = {}
    
    def reset(self):
        self.stage = "idle"
        self.context = {}

    def handle(self, user_msg: str):
        """Processes user input through the article writing workflow."""
        msg_lower = user_msg.strip().lower()

        if self.stage == "idle":
            if "write" in msg_lower or "new article" in msg_lower:
                self.stage = "awaiting_context"
                return "Great! Let's write an article. First, please tell me: 1. What industry or topic is this for? 2. Who is the target audience?"
            return None

        elif self.stage == "awaiting_context":
            self.context["description"] = user_msg
            self.stage = "generating_titles"
            return self._generate_titles()

        elif self.stage == "awaiting_title_choice":
            self.context["chosen_title"] = user_msg
            self.context["title"] = user_msg
            self.stage = "generating_blog_ideas"
            return self._generate_blog_ideas()

        elif self.stage == "awaiting_blog_choice":
            self.context["chosen_blog"] = user_msg
            self.context["blog_idea"] = user_msg
            self.stage = "generating_final_article"
            return self._generate_article()

        return None

    def _generate_titles(self):
        titles = call_gemini("generate_titles", context_vars={"description": self.context["description"]})
        self.context["titles"] = titles
        self.stage = "awaiting_title_choice"
        return f"Here are 5 title options. Please copy and paste the one you'd like to use:\n\n{titles}"

    def _generate_blog_ideas(self):
        ideas = call_gemini("generate_blog_ideas", context_vars=self.context)
        self.context["ideas"] = ideas
        self.stage = "awaiting_blog_choice"
        return f"Excellent. Now, here are 5 blog ideas based on that title. Please pick one to develop:\n\n{ideas}"

    def _generate_article(self):
        context_vars = {
            "title": self.context.get("title", ""),
            "blog_idea": self.context.get("chosen_blog", ""),
            "description": self.context.get("description", "")
        }
        article = call_gemini("generate_article", context_vars=context_vars)
        final_response = f"**Here is your complete article:**\n\n---\n\n{article}"
        self.reset()
        return final_response


# === Intent Detection ===
def detect_intent(msg: str):
    msg_lower = msg.lower()
    if "summary" in msg_lower or "summarize" in msg_lower: 
        return "summary"
    if "topic" in msg_lower or "suggest" in msg_lower: 
        return "topic"
    if "compare" in msg_lower or "comparison" in msg_lower:
        return "compare"
    return "qa"


def extract_all_article_requests(user_msg: str):
    """
    Extract ALL article references from user message.
    
    Returns:
        list: List of article identifiers (can be ObjectIds, numbers, or titles)
        
    Examples:
        "compare article 1 and article 2" → ['1', '2']
        "summarize article AI in Healthcare" → ['AI in Healthcare']
        "compare article 6992db550e10cb898262e2a3 with article Machine Learning" → ['6992db550e10cb898262e2a3', 'Machine Learning']
    """
    msg_lower = user_msg.lower()
    identifiers = []
    
    # Pattern 1: Find all "article <ObjectId>" patterns
    objectid_matches = re.findall(r"article\s+([a-f0-9]{24})", msg_lower)
    identifiers.extend(objectid_matches)
    
    # Pattern 2: Find all "article <number>" patterns
    numeric_matches = re.findall(r"article\s+(\d+)", msg_lower)
    identifiers.extend(numeric_matches)
    
    # Pattern 3: Find potential title references
    # Split by "and", "with", "versus", "vs" to find multiple article mentions
    segments = re.split(r'\s+(?:and|with|versus|vs\.?|,)\s+', user_msg, flags=re.IGNORECASE)
    
    for segment in segments:
        # Look for "article <title>" in each segment
        article_match = re.search(r"article\s+([a-z0-9\s\-:,&]+)", segment.lower())
        if article_match:
            potential_title = article_match.group(1).strip()
            
            # Filter out numbers and ObjectIds (already captured above)
            if not potential_title.isdigit() and len(potential_title) != 24:
                # Filter out command words
                command_words = ['summarize', 'summary', 'explain', 'tell me about', 'what is', 'compare']
                is_command = any(cmd in potential_title.lower() for cmd in command_words)
                
                if not is_command and len(potential_title) > 2:
                    identifiers.append(potential_title)
    
    # Remove duplicates while preserving order
    seen = set()
    unique_identifiers = []
    for identifier in identifiers:
        if identifier not in seen:
            seen.add(identifier)
            unique_identifiers.append(identifier)
    
    return unique_identifiers


def extract_article_request(user_msg: str):
    """
    Extract first article reference (backward compatibility).
    For single-article operations.
    """
    all_articles = extract_all_article_requests(user_msg)
    return all_articles[0] if all_articles else None


# === Main Chat Engine Function ===
def get_bot_response(user_msg: str, text: str, writer_module: ArticleWriterModule) -> str:
    """
    Determines the user's intent and gets the appropriate response.
    This is the main entry point for the logic.
    """
    # First, check for simple greetings
    if re.match(r"^\s*(hi|hello|hey)\b.*", user_msg.lower()):
        return "Hi there! How can I help you today? You can ask me to summarize an article, suggest new topics, ask a question about it, compare articles, or write a new article."

    # Second, let the ArticleWriterModule try to handle it
    module_response = writer_module.handle(user_msg)
    if module_response:
        return module_response

    # Detect intent
    intent = detect_intent(user_msg)
    
    # === Handle Multi-Article Comparison ===
    if intent == "compare":
        article_identifiers = extract_all_article_requests(user_msg)
        
        if len(article_identifiers) < 2:
            return "To compare articles, please specify at least two articles. For example: 'compare article 1 and article 2' or 'compare AI in Healthcare with Machine Learning in Banking'."
        
        # Fetch all articles
        articles_data = []
        not_found = []
        
        for identifier in article_identifiers:
            article = get_article_by_id(identifier)
            if article:
                title = article.get("title", "")
                content = article.get("content", "")
                meta = article.get("meta", {}).get("description", "")
                articles_data.append({
                    "identifier": identifier,
                    "title": title,
                    "content": f"{title}\n{meta}\n{content}"
                })
                print(f" Retrieved article for comparison: '{title}'")
            else:
                not_found.append(identifier)
        
        # Handle missing articles
        if not_found:
            return f"I could not find the following article(s): {', '.join(not_found)}. Please check the article identifiers."
        
        if len(articles_data) < 2:
            return "I need at least two valid articles to perform a comparison."
        
        # Build comparison context
        comparison_text = ""
        for i, article_data in enumerate(articles_data, 1):
            comparison_text += f"\n\n=== Article {i}: {article_data['title']} ===\n{article_data['content']}\n"
        
        # Use comparison prompt
        return call_gemini("compare_articles", context_vars={
            "articles": comparison_text,
            "article_count": len(articles_data)
        })
    
    # === Handle Single Article Operations ===
    article_identifier = extract_article_request(user_msg)

    if article_identifier:
        article = get_article_by_id(article_identifier)

        if article:
            title = article.get("title", "")
            content = article.get("content", "")
            meta = article.get("meta", {}).get("description", "")

            # Provide context to LLM
            text = f"{title}\n{meta}\n{content}"
            
            print(f" Retrieved article: '{title}'")
        else:
            return f"I could not find an article matching '{article_identifier}' in the knowledge base. Please check the article title, ID, or ObjectId."

    # Handle based on intent
    if intent == "summary":
        return call_gemini("summary", context_vars={"text": text})
    elif intent == "topic":
        return call_gemini("suggest_topics", context_vars={"text": text})
    else:  # Default to Q&A
        return call_gemini("question_answering", context_vars={"text": text, "question": user_msg})

