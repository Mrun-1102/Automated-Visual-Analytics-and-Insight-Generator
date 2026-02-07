# preprocess_text.py - OPTIMIZED VERSION
import re
import langdetect
from collections import Counter

def extract_emojis(text: str) -> list:
    """Extract emojis from text (for counting, not removal)"""
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"   # emoticons
        "\U0001F300-\U0001F5FF"   # symbols & pictographs
        "\U0001F680-\U0001F6FF"   # transport & map symbols
        "\U0001F1E0-\U0001F1FF"   # flags
        "\U00002700-\U000027BF"   # dingbats
        "\U000024C2-\U0001F251"   # enclosed characters
        "]+",
        flags=re.UNICODE
    )
    return emoji_pattern.findall(text)

def remove_urls(text: str) -> str:
    return re.sub(r'http[s]?://\S+|www\.\S+', '', text)

def remove_html(text: str) -> str:
    return re.sub(r'<.*?>', '', text)

def normalize_whitespace(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()

def detect_language(text: str) -> str:
    try:
        return langdetect.detect(text)
    except:
        return "unknown"

def split_into_paragraphs(text: str):
    paragraphs = [p.strip() for p in re.split(r'\n+', text) if p.strip()]
    return paragraphs

# =========================================================
# TEXT TYPE DETECTION
# =========================================================

def detect_text_type(text: str) -> dict:
    """Detect the type/category of text with confidence score"""
    text_lower = text.lower()
    scores = {}
    
    # Code/Technical indicators
    code_indicators = ['function', 'class', 'import', 'def ', 'return', 'var ', 'const ', 'let ', 
                       'public', 'private', 'void', 'string', 'int', 'array', 'object']
    scores['code_technical'] = sum(1 for ind in code_indicators if ind in text_lower)
    
    # Business/Professional indicators
    business_indicators = ['revenue', 'profit', 'company', 'sales', 'market', 'business', 
                          'customer', 'strategy', 'growth', 'investment', 'roi', 'stakeholder']
    scores['business_professional'] = sum(1 for ind in business_indicators if ind in text_lower)
    
    # Academic/Research indicators
    academic_indicators = ['study', 'research', 'analysis', 'findings', 'hypothesis', 
                          'methodology', 'conclusion', 'abstract', 'experiment', 'data']
    scores['academic_research'] = sum(1 for ind in academic_indicators if ind in text_lower)
    
    # News/Article indicators
    news_indicators = ['reported', 'announced', 'according to', 'statement', 'official', 
                      'sources', 'breaking', 'update', 'press', 'journalist']
    scores['news_article'] = sum(1 for ind in news_indicators if ind in text_lower)
    
    # Social media indicators
    has_hashtags = bool(re.search(r'#\w+', text))
    has_mentions = bool(re.search(r'@\w+', text))
    is_short = len(text) < 300
    scores['social_casual'] = (has_hashtags * 3) + (has_mentions * 3) + (is_short * 2)
    
    # Marketing/Promotional indicators
    marketing_indicators = ['buy', 'sale', 'discount', 'offer', 'limited', 'free', 
                           'exclusive', 'deal', 'save', 'shop', 'order']
    scores['marketing_promotional'] = sum(1 for ind in marketing_indicators if ind in text_lower)
    
    # Educational/Tutorial indicators
    educational_indicators = ['learn', 'tutorial', 'guide', 'step', 'how to', 'lesson',
                             'course', 'teach', 'understand', 'explain']
    scores['educational_tutorial'] = sum(1 for ind in educational_indicators if ind in text_lower)
    
    # Customer Support indicators
    support_indicators = ['issue', 'problem', 'help', 'support', 'ticket', 'resolve',
                         'assist', 'troubleshoot', 'error', 'fix']
    scores['customer_support'] = sum(1 for ind in support_indicators if ind in text_lower)
    
    # Determine primary type
    if not scores or max(scores.values()) == 0:
        text_type = "general"
        confidence = "low"
    else:
        text_type = max(scores, key=scores.get)
        max_score = scores[text_type]
        total_score = sum(scores.values())
        confidence_ratio = max_score / total_score if total_score > 0 else 0
        
        if confidence_ratio > 0.6:
            confidence = "high"
        elif confidence_ratio > 0.4:
            confidence = "medium"
        else:
            confidence = "low"
    
    return {
        "primary_type": text_type.replace('_', ' ').title(),
        "confidence": confidence,
        "type_scores": scores,
        "all_types": sorted(scores.items(), key=lambda x: x[1], reverse=True)[:3]
    }

# =========================================================
# TONE DETECTION
# =========================================================

def detect_tone(text: str) -> dict:
    """Comprehensive tone detection with multiple dimensions"""
    text_lower = text.lower()
    
    # Formal indicators
    formal_words = ['hereby', 'therefore', 'furthermore', 'moreover', 'consequently', 
                   'thus', 'nevertheless', 'accordingly', 'henceforth', 'whereby']
    formal_score = sum(1 for word in formal_words if word in text_lower)
    
    # Casual indicators
    casual_words = ['gonna', 'wanna', 'yeah', 'yep', 'nope', 'ok', 'hey', 'cool', 
                   'awesome', 'stuff', 'things', 'kinda', 'sorta']
    casual_score = sum(1 for word in casual_words if word in text_lower)
    
    # Professional indicators
    professional_words = ['regarding', 'pursuant', 'respectfully', 'sincerely', 'cordially',
                         'professional', 'kindly', 'appreciate', 'distinguished']
    professional_score = sum(1 for word in professional_words if word in text_lower)
    
    # Urgency indicators
    urgent_words = ['urgent', 'immediately', 'asap', 'critical', 'emergency', 'now', 
                   'hurry', 'quick', 'fast', 'deadline', 'priority']
    urgent_score = sum(1 for word in urgent_words if word in text_lower)
    
    # Confidence indicators
    confident_words = ['certainly', 'definitely', 'absolutely', 'guaranteed', 'proven', 
                      'confirmed', 'clearly', 'obviously', 'undoubtedly', 'surely']
    confident_score = sum(1 for word in confident_words if word in text_lower)
    
    # Uncertainty indicators
    uncertain_words = ['maybe', 'perhaps', 'possibly', 'might', 'could', 'probably',
                      'seems', 'appears', 'presumably', 'allegedly']
    uncertain_score = sum(1 for word in uncertain_words if word in text_lower)
    
    # Persuasive indicators
    persuasive_words = ['should', 'must', 'need', 'essential', 'important', 'recommend',
                       'suggest', 'encourage', 'urge', 'advise']
    persuasive_score = sum(1 for word in persuasive_words if word in text_lower)
    
    # Empathetic indicators
    empathetic_words = ['understand', 'appreciate', 'sorry', 'apologize', 'thank',
                       'grateful', 'care', 'concern', 'sympathize', 'support']
    empathetic_score = sum(1 for word in empathetic_words if word in text_lower)
    
    # Analytical indicators
    analytical_words = ['analyze', 'evaluate', 'assess', 'examine', 'consider',
                       'compare', 'contrast', 'determine', 'investigate']
    analytical_score = sum(1 for word in analytical_words if word in text_lower)
    
    # Determine primary formality
    if formal_score > casual_score and formal_score > 0:
        formality = "formal"
    elif casual_score > formal_score and casual_score > 0:
        formality = "casual"
    elif professional_score > 0:
        formality = "professional"
    else:
        formality = "neutral"
    
    # Determine primary emotional tone
    tone_scores = {
        'urgent': urgent_score,
        'confident': confident_score,
        'uncertain': uncertain_score,
        'persuasive': persuasive_score,
        'empathetic': empathetic_score,
        'analytical': analytical_score
    }
    
    primary_emotional_tone = max(tone_scores, key=tone_scores.get) if max(tone_scores.values()) > 0 else "neutral"
    
    # Determine overall tone strength
    total_indicators = sum(tone_scores.values()) + formal_score + casual_score + professional_score
    if total_indicators > 10:
        tone_strength = "strong"
    elif total_indicators > 5:
        tone_strength = "moderate"
    elif total_indicators > 0:
        tone_strength = "subtle"
    else:
        tone_strength = "neutral"
    
    return {
        "formality": formality,
        "primary_emotional_tone": primary_emotional_tone,
        "tone_strength": tone_strength,
        "tone_dimensions": {
            "formal_score": formal_score,
            "casual_score": casual_score,
            "professional_score": professional_score,
            "urgent_score": urgent_score,
            "confident_score": confident_score,
            "uncertain_score": uncertain_score,
            "persuasive_score": persuasive_score,
            "empathetic_score": empathetic_score,
            "analytical_score": analytical_score
        },
        "dominant_tones": sorted(tone_scores.items(), key=lambda x: x[1], reverse=True)[:3]
    }

# =========================================================
# EMOJI ANALYSIS
# =========================================================

def analyze_emojis(emojis: list) -> dict:
    """Analyze emoji sentiment and patterns"""
    if not emojis:
        return {
            "emoji_count": 0,
            "has_emojis": False,
            "emoji_sentiment": "neutral"
        }
    
    # Categorize common emojis
    positive_emojis = ['😊', '😃', '😄', '😁', '🙂', '😍', '🥰', '😎', '🤗', '👍', '❤️', '💙', '💚', 
                      '✨', '⭐', '🌟', '🎉', '🎊', '👏', '🙌', '💯', '🔥', '✅']
    negative_emojis = ['😢', '😭', '😞', '😔', '😟', '😕', '🙁', '😤', '😠', '😡', '🤬', '💔', 
                      '😰', '😨', '😱', '👎', '❌', '⚠️']
    
    positive_count = sum(1 for emoji in emojis if emoji in positive_emojis)
    negative_count = sum(1 for emoji in emojis if emoji in negative_emojis)
    
    if positive_count > negative_count:
        emoji_sentiment = "positive"
    elif negative_count > positive_count:
        emoji_sentiment = "negative"
    else:
        emoji_sentiment = "neutral"
    
    return {
        "emoji_count": len(emojis),
        "has_emojis": True,
        "emoji_list": emojis[:10],  # First 10 emojis
        "emoji_sentiment": emoji_sentiment,
        "positive_emoji_count": positive_count,
        "negative_emoji_count": negative_count
    }

# =========================================================
# MAIN PREPROCESSING FUNCTION
# =========================================================

def preprocess_text(raw_text: str):
    """Optimized preprocessing with text type and tone detection"""
    
    # Extract emojis BEFORE cleaning (for sentiment analysis)
    emojis = extract_emojis(raw_text)
    emoji_analysis = analyze_emojis(emojis)
    
    # Light cleaning - KEEP EMOJIS for LLM sentiment analysis
    cleaned = raw_text
    cleaned = remove_urls(cleaned)
    cleaned = remove_html(cleaned)
    cleaned = normalize_whitespace(cleaned)
    
    # Language detection
    language = detect_language(cleaned)
    
    # Paragraph splitting
    paragraphs = split_into_paragraphs(cleaned)
    
    # Text type detection
    text_type_info = detect_text_type(cleaned)
    
    # Tone detection
    tone_info = detect_tone(cleaned)
    
    # Comprehensive metadata
    metadata = {
        "language": language,
        "original_length": len(raw_text),
        "clean_length": len(cleaned),
        "num_paragraphs": len(paragraphs),
        "paragraphs": paragraphs,
        
        # Text type
        "text_type": text_type_info,
        
        # Tone analysis
        "tone": tone_info,
        
        # Emoji analysis
        "emoji_analysis": emoji_analysis
    }
    
    return {
        "cleaned_text": cleaned,  # Contains emojis for better sentiment analysis
        "metadata": metadata
    }
