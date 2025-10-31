import smtplib
import schedule
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from urllib.parse import unquote
import re
from collections import defaultdict
from difflib import SequenceMatcher
from dotenv import load_dotenv
import os

# AI/ML imports - Local sentence transformers (FREE & FAST!)
try:
    from sentence_transformers import SentenceTransformer
    from sklearn.metrics.pairwise import cosine_similarity
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    print("⚠️  sentence-transformers not installed. Install for faster AI deduplication:")
    print("   pip install sentence-transformers")

# Load environment variables
load_dotenv()

# Configuration
CONFIG = {
    'sender_email': os.getenv('SENDER_EMAIL'),
    'sender_password': os.getenv('SENDER_PASSWORD'),
    'recipient_emails': os.getenv('RECIPIENT_EMAILS', '').split(','),
    'newsapi_key': os.getenv('NEWSAPI_KEY'),

    # OPTIMIZED Search Queries - Reduced from 80+ to 20 high-impact queries
    'search_queries': [
        # Major Exam Results & Dates (High Priority)
        'JEE Main results',
        'NEET UG results',
        'CUET exam',
        'GATE exam',

        # Admissions & Counselling
        'college admissions India',
        'JEE counselling',
        'NEET counselling',

        # Rankings & Placements
        'NIRF rankings',
        'IIT placements',
        'engineering placements',

        # Fees & Scholarships (Consolidated)
        'college fee hike India',
        'scholarship India',
        'education loan',
        'UGC scholarship',

        # University News
        'IIT news',
        'Delhi University',

        # Policy Updates
        'NEP education policy',
        'UGC notification',
        'AICTE guidelines',

        # General
        'entrance exam India',
    ],

    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587
}

# OPTIMIZED 5 Categories covering everything
ARTICLE_CATEGORIES = {
    'Admissions & Exams': [
        'admission', 'registration', 'apply', 'application', 'enroll',
        'exam date', 'schedule', 'postponed', 'cancelled', 'rescheduled',
        'counselling', 'seat allotment', 'merit list', 'cutoff',
    ],

    'Results & Declarations': [
        'results', 'declared', 'announced', 'result out',
        'admit card', 'answer key', 'scorecard', 'topper'
    ],

    'Placements & Rankings': [
        'placement', 'recruitment', 'salary', 'package', 'hiring',
        'ranking', 'ranked', 'nirf', 'accreditation',
    ],

    'Fees & Scholarships': [
        'fee', 'fees', 'tuition', 'cost', 'charges', 'fee hike',
        'scholarship', 'fellowship', 'stipend', 'grant', 'financial aid',
        'education loan', 'student loan',
    ],

    'Policy & News': [
        'policy', 'news', 'update', 'notification', 'circular',
        'nep', 'ugc', 'aicte', 'ministry', 'guidelines',
    ]
}


class FastAIDeduplicator:
    """
    Fast, FREE, LOCAL AI-powered deduplication using Sentence Transformers
    - No API quota limits
    - No internet required after initial download
    - 10-100x faster than Gemini API
    - Works offline
    """

    def __init__(self):
        self.model = None
        self.enabled = False
        self.cache = {}  # Cache embeddings for speed

        if SENTENCE_TRANSFORMERS_AVAILABLE:
            try:
                print("🚀 Initializing Fast AI Deduplication (Sentence Transformers)...")

                # First try to load from cache (offline mode) - much faster and no network needed
                try:
                    print("   Attempting to load cached model (offline mode)...")
                    self.model = SentenceTransformer('all-MiniLM-L6-v2', local_files_only=True)
                    self.enabled = True
                    print("✓ Fast AI Deduplication enabled (Using cached model)")
                    print("  Model: all-MiniLM-L6-v2 (Lightweight & Fast)")
                    return
                except Exception as cache_error:
                    print(f"   Cached model not found: {cache_error}")
                    print("   Attempting to download model from HuggingFace...")

                # If cache load fails, try downloading with timeout settings
                try:
                    import socket
                    # Set a reasonable timeout for downloads
                    socket.setdefaulttimeout(30)

                    self.model = SentenceTransformer('all-MiniLM-L6-v2')
                    self.enabled = True
                    print("✓ Fast AI Deduplication enabled (Model downloaded successfully)")
                    print("  Model: all-MiniLM-L6-v2 (Lightweight & Fast)")
                    print("  Note: Model is now cached for future offline use")
                except Exception as download_error:
                    print(f"⚠️  Failed to download model: {download_error}")
                    print("   This appears to be a network connectivity issue.")
                    print("   Possible solutions:")
                    print("   1. Check your internet connection")
                    print("   2. Try again later (HuggingFace may be experiencing issues)")
                    print("   3. Use a VPN if HuggingFace is blocked in your region")
                    print("   4. Manually download the model and place it in the cache")
                    print("   Falling back to rule-based deduplication for now...")
                    self.enabled = False

            except Exception as e:
                print(f"⚠️  Unexpected error initializing Sentence Transformers: {e}")
                print("   Falling back to rule-based deduplication")
                self.enabled = False
        else:
            print("⚠️  Fast AI Deduplication disabled: sentence-transformers not installed")
            print("   Install with: pip install sentence-transformers")
            print("   Using rule-based deduplication only")

    def get_article_text(self, article):
        """Get combined text for embedding"""
        title = article.get('title', '')
        description = article.get('description', '')
        return f"{title} {description}".strip()

    def get_embedding(self, text):
        """Get embedding for text with caching"""
        if not self.enabled or not text:
            return None

        # Check cache
        if text in self.cache:
            return self.cache[text]

        # Compute embedding
        embedding = self.model.encode(text, convert_to_tensor=False)
        self.cache[text] = embedding
        return embedding

    def calculate_semantic_similarity(self, text1, text2):
        """Calculate cosine similarity between two texts"""
        if not self.enabled:
            return 0.0

        try:
            emb1 = self.get_embedding(text1)
            emb2 = self.get_embedding(text2)

            if emb1 is None or emb2 is None:
                return 0.0

            # Calculate cosine similarity
            similarity = cosine_similarity(
                emb1.reshape(1, -1),
                emb2.reshape(1, -1)
            )[0][0]

            return float(similarity)

        except Exception as e:
            print(f"   ⚠️ Similarity calculation failed: {e}")
            return 0.0

    def is_duplicate_ai(self, article1, article2, threshold=0.80):
        """Check if two articles are duplicates using AI (faster threshold)"""
        if not self.enabled:
            return False

        text1 = self.get_article_text(article1)
        text2 = self.get_article_text(article2)

        if not text1 or not text2:
            return False

        similarity = self.calculate_semantic_similarity(text1, text2)
        return similarity >= threshold

    def remove_duplicates_ai(self, articles, rule_based_deduplicator):
        """Remove duplicates using FAST AI-powered semantic analysis"""
        if not self.enabled:
            print("   Fast AI deduplication not available, using rule-based only")
            return rule_based_deduplicator(articles)

        print(f"\n⚡ FAST AI Deduplication (Local, No API)...")
        print(f"   Processing {len(articles)} articles...")

        # First pass: Rule-based deduplication (faster)
        print("   Step 1: Rule-based deduplication...")
        unique_articles = rule_based_deduplicator(articles)
        print(f"   After rule-based: {len(unique_articles)} articles")

        # Second pass: FAST AI semantic deduplication
        print("   Step 2: AI semantic deduplication (local)...")

        # Pre-compute all embeddings in batch (MUCH faster)
        print("   Computing embeddings in batch...")
        texts = [self.get_article_text(art) for art in unique_articles]
        embeddings = self.model.encode(texts, show_progress_bar=False, convert_to_tensor=False)

        # Compute similarity matrix
        similarity_matrix = cosine_similarity(embeddings)

        # Find duplicates
        ai_unique = []
        duplicates_found = 0
        skip_indices = set()

        for i, article in enumerate(unique_articles):
            if i in skip_indices or not article.get('title', '').strip():
                continue

            is_duplicate = False

            # Check similarity with already-added articles
            for j in range(len(ai_unique)):
                # Find original index of this ai_unique article
                orig_idx = unique_articles.index(ai_unique[j])
                if similarity_matrix[i][orig_idx] >= 0.80:  # Threshold
                    is_duplicate = True
                    duplicates_found += 1
                    title_preview = article.get('title', '')[:50]
                    print(f"   ✗ AI detected duplicate: '{title_preview}...'")
                    break

            if not is_duplicate:
                ai_unique.append(article)

        print(f"✓ Fast AI removed {duplicates_found} semantic duplicates")
        print(f"✓ Final count: {len(ai_unique)} unique articles\n")

        return ai_unique


class NewsAnalyzer:
    """Analyzes and categorizes news"""

    @staticmethod
    def categorize_article(article):
        """Determine article category with priority scoring"""
        title = article.get('title', '').lower()
        description = article.get('description', '').lower()
        combined = title + ' ' + description

        # Score each category
        category_scores = {}
        for category, keywords in ARTICLE_CATEGORIES.items():
            score = 0
            for keyword in keywords:
                occurrences = combined.count(keyword)
                if occurrences > 0:
                    if keyword in title:
                        score += occurrences * 2
                    else:
                        score += occurrences
            category_scores[category] = score

        if category_scores and max(category_scores.values()) > 0:
            return max(category_scores, key=category_scores.get)

        return 'Miscellaneous'

    @staticmethod
    def get_important_dates(article):
        """Extract dates from article"""
        text = article.get('title', '') + ' ' + article.get('description', '')

        patterns = [
            r'\b\d{1,2}[-/]\d{1,2}[-/]\d{4}\b',
            r'\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b',
            r'\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4}\b'
        ]

        dates = []
        for pattern in patterns:
            dates.extend(re.findall(pattern, text, re.IGNORECASE))

        return list(set(dates))[:3] if dates else None


class NewsGatherer:
    """Fetches latest hot and trending news from multiple sources"""

    def __init__(self, search_queries, newsapi_key=None):
        self.search_queries = search_queries
        self.newsapi_key = newsapi_key
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        # Initialize FAST AI deduplicator (local, free)
        self.ai_deduplicator = FastAIDeduplicator()

    def fetch_from_newsapi(self, query):
        """Fetch trending news using NewsAPI"""
        if not self.newsapi_key or self.newsapi_key == 'your_newsapi_key':
            print(f"   Skipping NewsAPI (no valid API key)")
            return []

        url = f'https://newsapi.org/v2/everything'
        params = {
            'q': query,
            'sortBy': 'popularity',
            'language': 'en',
            'pageSize': 10,
            'apiKey': self.newsapi_key
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                articles = response.json().get('articles', [])

                filtered_articles = []
                now = datetime.now()
                for article in articles:
                    try:
                        pub_date_str = article.get('publishedAt', '')
                        if pub_date_str:
                            pub_date = datetime.fromisoformat(pub_date_str.replace('Z', '+00:00'))
                            pub_date_naive = pub_date.replace(tzinfo=None)
                            if now - pub_date_naive < timedelta(hours=24):
                                filtered_articles.append({
                                    'title': article.get('title', 'N/A'),
                                    'description': article.get('description', 'N/A'),
                                    'url': article.get('url', '#'),
                                    'link': article.get('url', '#'),
                                    'source': article.get('source', {}).get('name', 'NewsAPI'),
                                    'pubDate': pub_date_str
                                })
                    except Exception as e:
                        continue

                return filtered_articles
        except Exception as e:
            print(f"   Error fetching from NewsAPI for '{query}': {e}")

        return []

    def extract_source_from_title(self, title):
        """
        Extract actual news source from Google News title.
        Google News formats titles as: "Article Title - Source Name"
        Returns: (cleaned_title, source_name)
        """
        if not title:
            return title, 'Google News'

        # Common patterns in Google News titles:
        # "Article Title - The Indian Express"
        # "Article Title - Times of India"
        # "Article Title | Source Name"

        # Try to split by " - " (most common)
        if ' - ' in title:
            parts = title.rsplit(' - ', 1)  # Split from right, only once
            if len(parts) == 2:
                cleaned_title = parts[0].strip()
                source = parts[1].strip()
                # Verify source looks reasonable (not too long, not empty)
                if source and len(source) < 50 and len(source) > 2:
                    return cleaned_title, source

        # Try to split by " | "
        if ' | ' in title:
            parts = title.rsplit(' | ', 1)
            if len(parts) == 2:
                cleaned_title = parts[0].strip()
                source = parts[1].strip()
                if source and len(source) < 50 and len(source) > 2:
                    return cleaned_title, source

        # If no clear separator found, return original title and Google News as source
        return title, 'Google News'

    def fetch_from_google_news(self, query):
        """Fetch trending news from Google News RSS"""
        try:
            encoded_query = query.replace(' ', '+')
            url = f'https://news.google.com/rss/search?q={encoded_query}&hl=en-IN&gl=IN&ceid=IN:en'

            print(f"   Fetching from Google News: {url[:80]}...")
            response = requests.get(url, headers=self.headers, timeout=15)

            print(f"   Response status: {response.status_code}")

            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'xml')
                items = soup.find_all('item')
                print(f"   Found {len(items)} total items in RSS feed")

                items = items[:8]

                articles = []
                for item in items:
                    try:
                        link = item.link.string if item.link else '#'
                        if 'url=' in link:
                            link = unquote(link.split('url=')[1].split('&')[0])

                        description = 'Click to read full article'
                        if item.description:
                            desc_text = item.description.string
                            soup_desc = BeautifulSoup(desc_text, 'html.parser')
                            description = soup_desc.get_text(strip=True)[:200]

                        title_raw = item.title.string if item.title else 'No Title'

                        # FIX 1: Extract actual source from title
                        title_clean, source_name = self.extract_source_from_title(title_raw)

                        articles.append({
                            'title': title_clean,
                            'description': description,
                            'link': link,
                            'source': source_name,  # Now shows actual source!
                            'pubDate': item.pubDate.string if item.pubDate else 'Recent',
                            'url': link
                        })
                        print(f"   ✓ Parsed: {title_clean[:60]} [Source: {source_name}]")
                    except Exception as e:
                        print(f"   ✗ Error parsing item: {e}")
                        continue

                return articles
            else:
                print(f"   ✗ Failed to fetch: Status {response.status_code}")
        except Exception as e:
            print(f"   ✗ Error fetching from Google News for '{query}': {e}")

        return []

    def normalize_text(self, text):
        """Advanced text normalization for comparison"""
        if not text:
            return ""

        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        text = ' '.join(text.split())

        filler_words = {'the', 'a', 'an', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from'}
        words = [w for w in text.split() if w not in filler_words]

        return ' '.join(words)

    def calculate_similarity(self, text1, text2):
        """Calculate similarity ratio between two texts"""
        norm1 = self.normalize_text(text1)
        norm2 = self.normalize_text(text2)

        if not norm1 or not norm2:
            return 0.0

        if norm1 == norm2:
            return 1.0

        if len(norm1) > 20 and len(norm2) > 20:
            if norm1 in norm2 or norm2 in norm1:
                return 0.95

        words1 = set(norm1.split())
        words2 = set(norm2.split())

        if len(words1) > 2 and len(words2) > 2:
            intersection = words1.intersection(words2)
            union = words1.union(words2)
            jaccard = len(intersection) / len(union) if union else 0

            sequence_match = SequenceMatcher(None, norm1, norm2).ratio()

            combined_score = (jaccard * 0.6) + (sequence_match * 0.4)

            return combined_score

        return 0.0

    def is_duplicate(self, article1, article2, threshold=0.75):
        """Enhanced duplicate detection using multiple signals"""
        title_similarity = self.calculate_similarity(
            article1.get('title', ''),
            article2.get('title', '')
        )

        if title_similarity >= threshold:
            return True

        if title_similarity >= 0.6:
            desc_similarity = self.calculate_similarity(
                article1.get('description', ''),
                article2.get('description', '')
            )

            combined = (title_similarity * 0.7) + (desc_similarity * 0.3)
            if combined >= threshold:
                return True

        url1 = article1.get('url', '') or article1.get('link', '')
        url2 = article2.get('url', '') or article2.get('link', '')

        if url1 and url2 and url1 == url2:
            return True

        return False

    def remove_duplicates_rule_based(self, articles):
        """Rule-based duplicate detection (fallback method)"""
        unique_articles = []

        print(f"\n🔍 Removing duplicates from {len(articles)} articles...")

        for article in articles:
            if not article.get('title', '').strip():
                continue

            is_duplicate = False
            for existing in unique_articles:
                if self.is_duplicate(article, existing):
                    is_duplicate = True
                    print(f"   ✗ Duplicate found: '{article.get('title', '')[:60]}...'")
                    break

            if not is_duplicate:
                unique_articles.append(article)

        print(f"✓ Removed {len(articles) - len(unique_articles)} duplicates")
        print(f"✓ {len(unique_articles)} unique articles remaining\n")

        return unique_articles

    def remove_duplicates(self, articles):
        """Remove duplicate articles using Fast AI + rule-based detection"""
        return self.ai_deduplicator.remove_duplicates_ai(
            articles,
            self.remove_duplicates_rule_based
        )

    def score_article_popularity(self, article):
        """Score article based on popularity indicators"""
        score = 0

        title = article.get('title', '').lower()
        description = article.get('description', '').lower()
        combined_text = title + ' ' + description

        very_high_impact = [
            'postponed', 'cancelled', 'canceled', 'delayed', 'breaking', 'urgent',
            'results released', 'results out', 'results declared',
            'admission open', 'registration open', 'exam date announced',
            'last date', 'deadline', 'extended'
        ]

        for keyword in very_high_impact:
            if keyword in combined_text:
                score += 5

        high_impact = [
            'iit', 'jee', 'neet', 'cuet', 'upsc', 'gate', 'cat', 'clat',
            'announced', 'declaration', 'notification', 'admit card',
            'cutoff', 'merit list', 'rank list', 'counselling',
            'seat allotment', 'all india', 'national'
        ]

        for keyword in high_impact:
            if keyword in combined_text:
                score += 3

        medium_impact = [
            'exam', 'test', 'entrance', 'university', 'college',
            'course', 'admission', 'placement', 'scholarship',
            'ranking', 'nirf', 'fee', 'registration'
        ]

        for keyword in medium_impact:
            if keyword in combined_text:
                score += 2

        return score

    def get_news(self):
        """Get trending/hot news from all search queries"""
        print(f"\n🔥 Fetching HOT & TRENDING news from last 24 hours...")
        print(f"🔍 OPTIMIZED: {len(self.search_queries)} targeted search queries\n")

        all_articles = []

        for query in self.search_queries:
            print(f"📌 Searching: '{query}'")

            articles = self.fetch_from_newsapi(query)

            if not articles:
                articles = self.fetch_from_google_news(query)

            print(f"   Found {len(articles)} articles")

            for article in articles:
                article['search_query'] = query
                all_articles.append(article)

        # Enhanced duplicate removal
        unique_articles = self.remove_duplicates(all_articles)

        # Score and categorize
        print(f"📊 Scoring and categorizing articles...\n")
        for article in unique_articles:
            article['popularity_score'] = self.score_article_popularity(article)
            article['category'] = NewsAnalyzer.categorize_article(article)
            article['important_dates'] = NewsAnalyzer.get_important_dates(article)

        # Sort by popularity
        unique_articles.sort(key=lambda x: x['popularity_score'], reverse=True)

        # Separate articles into top 5 and extended lists per category
        category_articles = defaultdict(list)

        for article in unique_articles:
            category_articles[article['category']].append(article)

        top_articles = []
        extended_articles = []
        top_per_category = 5
        extended_per_category = 15

        print(f"📋 Separating articles: Top {top_per_category} per category + Extended articles...\n")

        for category_name in ARTICLE_CATEGORIES.keys():
            if category_name in category_articles:
                articles_in_cat = category_articles[category_name]
                articles_in_cat.sort(key=lambda x: x['popularity_score'], reverse=True)

                top_5 = articles_in_cat[:top_per_category]
                top_articles.extend(top_5)

                extended = articles_in_cat[top_per_category:top_per_category + extended_per_category]
                extended_articles.extend(extended)

                print(f"   ✓ {category_name}: {len(top_5)} top + {len(extended)} extended articles")

        top_articles.sort(key=lambda x: x['popularity_score'], reverse=True)
        extended_articles.sort(key=lambda x: x['popularity_score'], reverse=True)

        top_category_counts = defaultdict(int)
        extended_category_counts = defaultdict(int)

        for article in top_articles:
            top_category_counts[article['category']] += 1

        for article in extended_articles:
            extended_category_counts[article['category']] += 1

        print(f"\n📊 Final Article Distribution:")
        print(f"\n📌 TOP ARTICLES (Main Section):")
        for category_name in ARTICLE_CATEGORIES.keys():
            count = top_category_counts.get(category_name, 0)
            print(f"   {category_name}: {count} articles")

        print(f"\n📌 EXTENDED ARTICLES (Clipped Section):")
        for category_name in ARTICLE_CATEGORIES.keys():
            count = extended_category_counts.get(category_name, 0)
            print(f"   {category_name}: {count} articles")

        total_articles = len(top_articles) + len(extended_articles)
        print(f"\n✓ Total: {len(top_articles)} top + {len(extended_articles)} extended = {total_articles} articles\n")

        return {'top': top_articles, 'extended': extended_articles}


class EmailSender:
    """Handles email sending with advanced features"""

    def __init__(self, sender_email, sender_password, smtp_server, smtp_port):
        self.sender_email = sender_email
        self.sender_password = sender_password
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port

    def organize_by_category(self, articles):
        """Organize articles by category"""
        categories = defaultdict(list)
        for article in articles:
            cat = article.get('category', 'Miscellaneous')
            categories[cat].append(article)
        return categories

    def create_category_section(self, category_name, articles, show_count=True):
        """
        Create HTML for a category section
        FIX 3: Added show_count parameter to control count display
        """
        category_colors = {
            'Admissions & Exams': {'bg': '#e3f2fd', 'border': '#1976d2', 'badge_bg': '#bbdefb', 'badge_color': '#0d47a1'},
            'Results & Declarations': {'bg': '#fff3e0', 'border': '#f57c00', 'badge_bg': '#ffe0b2', 'badge_color': '#e65100'},
            'Placements & Rankings': {'bg': '#f3e5f5', 'border': '#7b1fa2', 'badge_bg': '#e1bee7', 'badge_color': '#6a1b9a'},
            'Fees & Scholarships': {'bg': '#e8f5e9', 'border': '#388e3c', 'badge_bg': '#c8e6c9', 'badge_color': '#2e7d32'},
            'Policy & News': {'bg': '#fce4ec', 'border': '#c2185b', 'badge_bg': '#f8bbd0', 'badge_color': '#880e4f'},
        }

        colors = category_colors.get(category_name, {
            'bg': '#f5f5f5',
            'border': '#757575',
            'badge_bg': '#e0e0e0',
            'badge_color': '#424242'
        })

        # FIX 3: Conditionally show count based on show_count parameter
        count_display = f" ({len(articles)})" if show_count else ""

        html = f"""
        <div style="margin-bottom: 20px;">
            <div style="background-color: {colors['border']}; color: white; padding: 8px 14px; border-radius: 3px 3px 0 0; font-weight: 700; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px;">
                📌 {category_name}{count_display}
            </div>
        """

        for idx, article in enumerate(articles, 1):
            title = article.get('title', 'N/A')
            link = article.get('link') or article.get('url') or '#'
            query = article.get('search_query', 'General')
            score = article.get('popularity_score', 0)
            important_dates = article.get('important_dates')

            if score >= 15:
                importance = "★★★"
                border_color = "#d32f2f"
                badge_bg = "#ffebee"
                badge_color = "#c62828"
            elif score >= 8:
                importance = "★★"
                border_color = "#f57c00"
                badge_bg = "#fff3e0"
                badge_color = "#e65100"
            else:
                importance = "★"
                border_color = "#0288d1"
                badge_bg = "#e1f5fe"
                badge_color = "#01579b"

            if len(title) > 120:
                title = title[:117] + '...'

            source = article.get('source', 'Unknown Source')
            if len(source) > 30:
                source = source[:27] + '...'

            date_info = ""
            if important_dates:
                date_info = f'<div style="margin: 4px 0 0 0; color: #e74c3c; font-size: 10px; font-weight: 600;">📅 {", ".join(important_dates[:2])}</div>'

            html += f"""
            <div style="padding: 12px 14px; background-color: #ffffff; border-bottom: 1px solid #e0e0e0; border-left: 3px solid {border_color}; display: flex; align-items: flex-start; gap: 10px;">
                <span style="display: inline-flex; align-items: center; justify-content: center; background-color: {badge_bg}; color: {badge_color}; width: 24px; height: 24px; min-width: 24px; border-radius: 2px; font-weight: 700; font-size: 11px; flex-shrink: 0;">{idx}</span>

                <div style="flex: 1; min-width: 0;">
                    <div style="display: flex; gap: 5px; flex-wrap: wrap; margin-bottom: 4px;">
                        <span style="background-color: {badge_bg}; color: {badge_color}; padding: 1px 6px; border-radius: 2px; font-size: 9px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.3px; white-space: nowrap;">{importance}</span>
                        <span style="background-color: #e3f2fd; color: #1565c0; padding: 1px 6px; border-radius: 2px; font-size: 8px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.2px; white-space: nowrap;">📰 {source}</span>
                        <span style="background-color: #f5f5f5; color: #616161; padding: 1px 6px; border-radius: 2px; font-size: 8px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.2px;">{query[:25]}</span>
                    </div>

                    <h3 style="margin: 4px 0; color: #212121; font-size: 13px; line-height: 1.4; font-weight: 600;">{title}</h3>
                    {date_info}

                    <a href="{link}" target="_blank" style="display: inline-block; margin-top: 6px; padding: 4px 10px; background-color: {colors['border']}; color: white; text-decoration: none; border-radius: 2px; font-weight: 600; font-size: 10px; text-transform: uppercase; letter-spacing: 0.3px;">
                        Read →
                    </a>
                </div>
            </div>
            """

        html += """</div>"""
        return html

    def create_email_body(self, articles_data):
        """Create HTML email body with categorized news and statistics"""
        current_time = datetime.now()

        top_articles = articles_data.get('top', [])
        extended_articles = articles_data.get('extended', [])

        top_categories = self.organize_by_category(top_articles)
        extended_categories = self.organize_by_category(extended_articles)

        # FIX 2: Calculate TOTAL counts (top + extended) for statistics
        counts = {cat: len(top_categories.get(cat, [])) + len(extended_categories.get(cat, []))
                  for cat in ARTICLE_CATEGORIES.keys()}
        counts['Miscellaneous'] = len(top_categories.get('Miscellaneous', [])) + len(extended_categories.get('Miscellaneous', []))

        html = f"""
        <html>
            <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; line-height: 1.5; color: #333; background-color: #f5f5f5; padding: 15px; margin: 0;">
                <div style="max-width: 750px; margin: 0 auto; background-color: white; border-radius: 6px; overflow: hidden; box-shadow: 0 1px 8px rgba(0,0,0,0.1);">

                    <!-- Header -->
                    <div style="background: linear-gradient(135deg, #001a4d 0%, #003d99 100%); color: white; padding: 20px; text-align: center;">
                        <h1 style="margin: 0; font-size: 18px; font-weight: 700; letter-spacing: -0.3px;">📰 Daily News Digest</h1>
                        <p style="margin: 6px 0 0 0; font-size: 11px; opacity: 0.85;">{current_time.strftime('%B %d, %Y')}</p>
                        <p style="margin: 4px 0 0 0; font-size: 10px; opacity: 0.75;">⚡ Powered by Fast AI Deduplication (Local & Free)</p>
                    </div>

                    <!-- Stats -->
                    <div style="background-color: #fafafa; padding: 16px 20px; border-bottom: 1px solid #e0e0e0;">
                        <div style="display: flex; gap: 10px; justify-content: space-around; flex-wrap: wrap;">
        """

        category_stats = [
            ('Admissions & Exams', counts.get('Admissions & Exams', 0), '#e3f2fd', '#1565c0', '📝'),
            ('Results & Declarations', counts.get('Results & Declarations', 0), '#fff3e0', '#e65100', '📊'),
            ('Placements & Rankings', counts.get('Placements & Rankings', 0), '#f3e5f5', '#6a1b9a', '🏆'),
            ('Fees & Scholarships', counts.get('Fees & Scholarships', 0), '#e8f5e9', '#2e7d32', '💰'),
            ('Policy & News', counts.get('Policy & News', 0), '#fce4ec', '#c2185b', '📋'),
        ]

        for cat_name, count, bg_color, text_color, emoji in category_stats:
            border_style = f"1px solid {text_color}88"

            html += f"""
                            <div style="background-color: {bg_color}; padding: 10px 14px; border-radius: 6px; text-align: center; flex: 1; min-width: 110px; border: {border_style};">
                                <p style="margin: 0; color: {text_color}; font-size: 20px; font-weight: 700;">{count}</p>
                                <p style="margin: 3px 0 0 0; color: {text_color}; font-size: 9px; text-transform: uppercase; letter-spacing: 0.3px; font-weight: 600;">{emoji} {cat_name.split('&')[0].strip()}</p>
                            </div>
            """

        html += """
                        </div>
                    </div>

                    <!-- Content - TOP 5 ARTICLES PER CATEGORY -->
                    <div style="padding: 20px;">
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 12px 16px; border-radius: 6px; margin-bottom: 20px; text-align: center;">
                            <h2 style="margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.5px;">⭐ TOP 5 ARTICLES PER CATEGORY</h2>
                            <p style="margin: 4px 0 0 0; font-size: 11px; opacity: 0.9;">Most important and trending news</p>
                        </div>
        """

        category_order = list(ARTICLE_CATEGORIES.keys()) + ['Miscellaneous']

        # FIX 3: Pass show_count=False for top articles
        for cat in category_order:
            if cat in top_categories and top_categories[cat]:
                html += self.create_category_section(cat, top_categories[cat], show_count=False)

        html += """
                    </div>
        """

        if extended_articles:
            padding_content = """
                    <!-- Padding for Gmail clipping -->
                    <div style="height: 1px; overflow: hidden; opacity: 0;">
            """
            lorem = "Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. " * 200
            padding_content += f"<p>{lorem}</p>" * 15
            padding_content += """
                    </div>
            """
            html += padding_content

            html += """
                    <!-- Extended Articles Section -->
                    <div style="padding: 20px; border-top: 3px solid #e0e0e0;">
                        <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); color: white; padding: 12px 16px; border-radius: 6px; margin-bottom: 20px; text-align: center;">
                            <h2 style="margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.5px;">📰 MORE ESSENTIAL NEWS</h2>
                            <p style="margin: 4px 0 0 0; font-size: 11px; opacity: 0.9;">Additional important articles by category</p>
                        </div>
            """

            # FIX 3: Pass show_count=True for extended articles
            for cat in category_order:
                if cat in extended_categories and extended_categories[cat]:
                    html += self.create_category_section(cat, extended_categories[cat], show_count=True)

            html += """
                    </div>
            """

        html += """
                    <!-- Footer -->
                    <div style="background-color: #fafafa; padding: 15px 20px; text-align: center; border-top: 1px solid #e0e0e0;">
                        <p style="font-size: 10px; color: #757575; margin: 0;">
                            Daily education & college news • Curated with Fast AI (Local & Free)
                        </p>
                    </div>
                </div>
            </body>
        </html>
        """
        return html

    def send_email(self, recipient_emails, articles_data):
        """Send email to recipients"""
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.sender_email, self.sender_password)

            for recipient in recipient_emails:
                msg = MIMEMultipart('alternative')
                msg['Subject'] = f'📰 Daily News - {datetime.now().strftime("%b %d, %Y")}'
                msg['From'] = self.sender_email
                msg['To'] = recipient

                html = self.create_email_body(articles_data)
                msg.attach(MIMEText(html, 'html'))

                server.send_message(msg)
                print(f"✓ Email sent to {recipient}")

            server.quit()
            print("✓ All emails sent successfully!")
            return True

        except smtplib.SMTPAuthenticationError:
            print("✗ Authentication failed. Check email and app password.")
        except Exception as e:
            print(f"✗ Error sending email: {e}")

        return False


class NewsScheduler:
    """Manages scheduled tasks"""

    def __init__(self, config):
        self.config = config
        self.gatherer = NewsGatherer(
            config['search_queries'],
            config.get('newsapi_key')
        )
        self.sender = EmailSender(
            config['sender_email'],
            config['sender_password'],
            config['smtp_server'],
            config['smtp_port']
        )

    def send_news(self):
        """Fetch hot news and send emails"""
        print(f"\n{'='*70}")
        print(f"📬 Hot News Delivery: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*70}")

        articles_data = self.gatherer.get_news()

        if articles_data and (articles_data.get('top') or articles_data.get('extended')):
            self.sender.send_email(
                self.config['recipient_emails'],
                articles_data
            )
        else:
            print("✗ No hot/trending articles found to send.")

    def schedule_daily(self, time_str='09:00'):
        """Schedule news delivery at specific time"""
        print(f"\n{'='*70}")
        print(f"✓ OPTIMIZED News Scheduler Started!")
        print(f"{'='*70}")
        print(f"Time: {time_str} daily")
        print(f"Recipients: {', '.join(self.config['recipient_emails'])}")
        print(f"Topics: {len(self.config['search_queries'])} optimized queries (reduced from 80+)")
        print(f"Mode: Fast AI Deduplication (Local, Free, No API)")
        print(f"Features: 5 Smart Categories • Fast Processing • No API Quota Limits")
        print(f"Categories: {', '.join(ARTICLE_CATEGORIES.keys())}")
        print(f"{'='*70}")
        print("Press Ctrl+C to stop.\n")

        schedule.every().day.at(time_str).do(self.send_news)

        while True:
            schedule.run_pending()
            time.sleep(60)

    def send_now(self):
        """Send news immediately"""
        print("\n🚀 Sending OPTIMIZED Daily Digest immediately for testing...")
        self.send_news()


# Main execution
if __name__ == '__main__':
    # Validate environment variables
    if not CONFIG['sender_email'] or not CONFIG['sender_password']:
        print("❌ Error: SENDER_EMAIL and SENDER_PASSWORD must be set in .env file")
        exit(1)

    if not CONFIG['recipient_emails'] or CONFIG['recipient_emails'] == ['']:
        print("❌ Error: RECIPIENT_EMAILS must be set in .env file")
        exit(1)

    scheduler = NewsScheduler(CONFIG)

    # Option 1: Send news immediately (testing)
    scheduler.send_now()

    # Option 2: Schedule daily delivery (uncomment to use)
    # scheduler.schedule_daily(time_str='09:00')
