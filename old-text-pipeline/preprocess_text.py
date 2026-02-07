# preprocess_text.py
import re
import langdetect


def remove_emojis(text: str) -> str:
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
    return emoji_pattern.sub(r'', text)


def remove_urls(text: str) -> str:
    return re.sub(r'http[s]?://\S+|www\.\S+', '', text)


def remove_html(text: str) -> str:
    return re.sub(r'<.*?>', '', text)


def clean_special_chars(text: str) -> str:
    return re.sub(r'[^a-zA-Z0-9.,!?:;\'"() \n]', ' ', text)


def normalize_whitespace(text: str) -> str:
    return re.sub(r'\s+', ' ', text).strip()


def detect_language(text: str) -> str:
    try:
        return langdetect.detect(text)
    except:
        return "unknown"


def split_into_paragraphs(text: str):
    paragraphs = [p.strip() for p in re.split(r'[\n\.]', text) if p.strip()]
    return paragraphs


def preprocess_text(raw_text: str):
    cleaned = raw_text
    cleaned = remove_emojis(cleaned)
    cleaned = remove_urls(cleaned)
    cleaned = remove_html(cleaned)
    cleaned = clean_special_chars(cleaned)
    cleaned = normalize_whitespace(cleaned)

    language = detect_language(cleaned)
    paragraphs = split_into_paragraphs(cleaned)

    metadata = {
        "language": language,
        "original_length": len(raw_text),
        "clean_length": len(cleaned),
        "num_paragraphs": len(paragraphs),
        "paragraphs": paragraphs
    }

    return {
        "cleaned_text": cleaned,
        "metadata": metadata
    }

