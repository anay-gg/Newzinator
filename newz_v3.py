import smtplib
import schedule
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import json
from urllib.parse import unquote
import re
from collections import defaultdict
from difflib import SequenceMatcher
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Configuration
CONFIG = {
    'sender_email': os.getenv('SENDER_EMAIL'),
    'sender_password': os.getenv('SENDER_PASSWORD'),
    'recipient_emails': os.getenv('RECIPIENT_EMAILS', '').split(','),
    'newsapi_key': os.getenv('NEWSAPI_KEY'),
    'huggingface_api_key': os.getenv('HUGGINGFACE_API_KEY'),  # Free API
    
    # Comprehensive search queries covering all college/education domains
    'search_queries': [
        # Major Exams
        'IIT JEE results', 'NEET results', 'CUET examination', 'JEE Advanced', 'JEE Main',
        'GATE exam', 'CAT exam', 'CLAT exam', 'UPSC examination',
        
        # Universities & Admissions
        'Delhi University admissions', 'Mumbai University', 'Bangalore University',
        'college admissions India', 'university admissions', 'entrance exam',
        
        # Rankings & Quality
        'NIRF rankings', 'college rankings India', 'best engineering colleges',
        'top medical colleges', 'university ranking',
        
        # Placements & Careers
        'college placements', 'campus recruitment', 'engineering placements',
        'highest package', 'placement statistics',
        
        # Fees & Scholarships
        'college scholarships', 'admission scholarship', 'fee structure colleges',
        'education loan', 'merit scholarship',
        
        # Counselling & Seats
        'college counselling', 'seat allotment', 'admission counselling',
        'merit list colleges', 'cutoff marks',
        
        # Programs & Courses
        'college courses India', 'engineering college news', 'medical college registration',
        'MBA admissions', 'law college',
        
        # Policy & Updates
        'NEP education policy', 'UGC circular', 'education ministry',
        'college notification', 'university update'
    ],
    
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587
}

# OPTIMIZED 5 Categories covering everything
ARTICLE_CATEGORIES = {
    'Admissions & Exams': [
        # Admissions
        'admission', 'registration', 'register', 'apply', 'application', 'enroll',
        'registration open', 'registration starts', 'last date', 'deadline',
        # Exam Dates
        'exam date', 'schedule', 'date announced', 'postponed', 'cancelled',
        'canceled', 'rescheduled', 'exam postponed', 'exam schedule', 'test date',
        # Counselling
        'counselling', 'counseling', 'seat allotment', 'seat allocation',
        'merit list', 'cutoff', 'cut off', 'choice filling'
    ],
    
    'Results & Declarations': [
        'results', 'declared', 'announced', 'declaration', 'result out',
        'results out', 'rank list', 'admit card', 'answer key', 'scorecard',
        'marks', 'qualifying', 'qualified', 'toppers', 'topper'
    ],
    
    'Placements & Rankings': [
        # Placements
        'placement', 'placed', 'recruitment', 'recruiter', 'job', 'salary',
        'offer', 'placement drive', 'campus placement', 'highest package',
        'average package', 'placement record', 'hiring',
        # Rankings
        'ranking', 'ranked', 'best', 'top', 'nirf', 'review', 'rating',
        'accreditation', 'recognition', 'approved'
    ],
    
    'Fees & Scholarships': [
        'fee', 'fees', 'scholarship', 'financial aid', 'cost', 'tuition',
        'charges', 'waiver', 'grant', 'stipend', 'fellowship', 'loan',
        'education loan', 'fee refund', 'fee structure', 'payment'
    ],
    
    'Policy & News': [
        'policy', 'news', 'update', 'announcement', 'notification', 'circular',
        'nep', 'ugc', 'aicte', 'mci', 'ministry', 'government', 'order',
        'guidelines', 'regulations', 'amendment', 'new rule', 'change'
    ]
}


class AIDeduplicator:
    """Uses FREE HuggingFace API to intelligently detect duplicate articles"""
    
    def __init__(self, api_key):
        self.api_key = api_key
        self.enabled = False
        self.api_url = "https://api-inference.huggingface.co/models/sentence-transformers/all-MiniLM-L6-v2"
        
        if api_key and api_key != 'your_huggingface_api_key':
            try:
                # Test the API
                headers = {"Authorization": f"Bearer {api_key}"}
                test_response = requests.post(
                    self.api_url,
                    headers=headers,
                    json={"inputs": ["test"]},
                    timeout=10
                )
                if test_response.status_code in [200, 503]:  # 503 means model loading
                    self.enabled = True
                    print("✓ HuggingFace AI-powered deduplication enabled (100% FREE)")
                    print("  Using: sentence-transformers/all-MiniLM-L6-v2")
                else:
                    print(f"⚠ HuggingFace API test failed: {test_response.status_code}")
                    print("  Falling back to traditional deduplication")
            except Exception as e:
                print(f"⚠ HuggingFace initialization failed: {e}")
                print("  Falling back to traditional deduplication")
                self.enabled = False
        else:
            print("⚠ No HuggingFace API key provided - using traditional deduplication")
    
    def get_embeddings(self, texts):
        """Get semantic embeddings from HuggingFace API"""
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    self.api_url,
                    headers=headers,
                    json={"inputs": texts, "options": {"wait_for_model": True}},
                    timeout=30
                )
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 503:
                    # Model is loading, wait and retry
                    wait_time = 10 * (attempt + 1)
                    print(f"   Model loading... waiting {wait_time}s (attempt {attempt + 1}/{max_retries})")
                    time.sleep(wait_time)
                else:
                    print(f"   API error: {response.status_code}")
                    return None
                    
            except Exception as e:
                print(f"   Error getting embeddings: {e}")
                if attempt < max_retries - 1:
                    time.sleep(5)
                else:
                    return None
        
        return None
    
    def cosine_similarity(self, vec1, vec2):
        """Calculate cosine similarity between two vectors"""
        import math
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        magnitude1 = math.sqrt(sum(a * a for a in vec1))
        magnitude2 = math.sqrt(sum(b * b for b in vec2))
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 * magnitude2)
    
    def check_duplicates_batch(self, articles_batch, similarity_threshold=0.85):
        """
        Use HuggingFace embeddings to check if articles are duplicates
        Returns indices of articles that are duplicates
        """
        if not self.enabled or len(articles_batch) < 2:
            return []
        
        try:
            # Prepare article texts for embedding
            article_texts = []
            for article in articles_batch:
                title = article.get('title', 'N/A')
                source = article.get('source', 'Unknown')
                # Combine title and source for better context
                article_texts.append(f"{title}")
            
            print(f"   Getting AI embeddings for {len(article_texts)} articles...")
            
            # Get embeddings from HuggingFace
            embeddings = self.get_embeddings(article_texts)
            
            if not embeddings or not isinstance(embeddings, list):
                print("   ⚠ Failed to get embeddings, using traditional method")
                return []
            
            # Find duplicates by comparing embeddings
            indices_to_remove = []
            checked_pairs = set()
            
            for i in range(len(embeddings)):
                if i in indices_to_remove:
                    continue
                    
                for j in range(i + 1, len(embeddings)):
                    if j in indices_to_remove:
                        continue
                    
                    pair = (i, j)
                    if pair in checked_pairs:
                        continue
                    checked_pairs.add(pair)
                    
                    # Calculate similarity
                    similarity = self.cosine_similarity(embeddings[i], embeddings[j])
                    
                    if similarity >= similarity_threshold:
                        print(f"   🔍 Duplicate found (similarity: {similarity:.2f}):")
                        print(f"      - Article {i}: {article_texts[i][:60]}...")
                        print(f"      - Article {j}: {article_texts[j][:60]}...")
                        indices_to_remove.append(j)  # Keep first, remove second
            
            return indices_to_remove
            
        except Exception as e:
            print(f"   ⚠ AI deduplication error: {e}")
            return []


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
                # Count occurrences and weight by keyword importance
                occurrences = combined.count(keyword)
                if occurrences > 0:
                    # Title matches get higher weight
                    if keyword in title:
                        score += occurrences * 2
                    else:
                        score += occurrences
            category_scores[category] = score
        
        # Return category with highest score, or Miscellaneous if no match
        if category_scores and max(category_scores.values()) > 0:
            return max(category_scores, key=category_scores.get)
        
        return 'Miscellaneous'
    
    @staticmethod
    def get_important_dates(article):
        """Extract dates from article"""
        text = article.get('title', '') + ' ' + article.get('description', '')
        
        # Multiple date patterns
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
    
    def __init__(self, search_queries, newsapi_key=None, huggingface_api_key=None):
        self.search_queries = search_queries
        self.newsapi_key = newsapi_key
        self.ai_deduplicator = AIDeduplicator(huggingface_api_key)
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
    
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
                        print(f"   Error parsing article date: {e}")
                        continue
                
                return filtered_articles
        except Exception as e:
            print(f"   Error fetching from NewsAPI for '{query}': {e}")
        
        return []
    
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
                        
                        title = item.title.string if item.title else 'No Title'
                        
                        # Extract source from title (Google News format: "Title - Source")
                        source = 'Google News'
                        if ' - ' in title:
                            parts = title.rsplit(' - ', 1)
                            if len(parts) == 2:
                                title = parts[0]
                                source = parts[1]
                        
                        articles.append({
                            'title': title,
                            'description': description,
                            'link': link,
                            'source': source,
                            'pubDate': item.pubDate.string if item.pubDate else 'Recent',
                            'url': link
                        })
                        print(f"   ✓ Parsed: {title[:60]}")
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
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove special characters but keep spaces
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        # Remove common filler words for better comparison
        filler_words = {'the', 'a', 'an', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from'}
        words = [w for w in text.split() if w not in filler_words]
        
        return ' '.join(words)
    
    def calculate_similarity(self, text1, text2):
        """Calculate similarity ratio between two texts using multiple methods"""
        norm1 = self.normalize_text(text1)
        norm2 = self.normalize_text(text2)
        
        if not norm1 or not norm2:
            return 0.0
        
        # Method 1: Exact match
        if norm1 == norm2:
            return 1.0
        
        # Method 2: Substring match for significantly different lengths
        if len(norm1) > 20 and len(norm2) > 20:
            if norm1 in norm2 or norm2 in norm1:
                return 0.95
        
        # Method 3: Word-level Jaccard similarity
        words1 = set(norm1.split())
        words2 = set(norm2.split())
        
        if len(words1) > 2 and len(words2) > 2:
            intersection = words1.intersection(words2)
            union = words1.union(words2)
            jaccard = len(intersection) / len(union) if union else 0
            
            # Method 4: Sequence matching for character-level similarity
            sequence_match = SequenceMatcher(None, norm1, norm2).ratio()
            
            # Combine both methods (weighted average)
            combined_score = (jaccard * 0.6) + (sequence_match * 0.4)
            
            return combined_score
        
        return 0.0
    
    def is_duplicate(self, article1, article2, threshold=0.75):
        """Enhanced duplicate detection using multiple signals"""
        # Compare titles
        title_similarity = self.calculate_similarity(
            article1.get('title', ''),
            article2.get('title', '')
        )
        
        # If titles are very similar, it's likely a duplicate
        if title_similarity >= threshold:
            return True
        
        # Additional check: if descriptions are also very similar
        if title_similarity >= 0.6:  # Moderate title similarity
            desc_similarity = self.calculate_similarity(
                article1.get('description', ''),
                article2.get('description', '')
            )
            
            # Combined score
            combined = (title_similarity * 0.7) + (desc_similarity * 0.3)
            if combined >= threshold:
                return True
        
        # URL-based deduplication (same article from different sources)
        url1 = article1.get('url', '') or article1.get('link', '')
        url2 = article2.get('url', '') or article2.get('link', '')
        
        if url1 and url2 and url1 == url2:
            return True
        
        return False
    
    def remove_duplicates_traditional(self, articles):
        """Traditional duplicate removal method"""
        unique_articles = []
        
        for article in articles:
            # Skip articles with empty titles
            if not article.get('title', '').strip():
                continue
            
            # Check against all already-added unique articles
            is_duplicate = False
            for existing in unique_articles:
                if self.is_duplicate(article, existing):
                    is_duplicate = True
                    print(f"   ✗ Duplicate: '{article.get('title', '')[:60]}...'")
                    break
            
            if not is_duplicate:
                unique_articles.append(article)
        
        return unique_articles
    
    def remove_duplicates(self, articles):
        """Remove duplicate articles using AI or traditional method"""
        print(f"\n🔍 Removing duplicates from {len(articles)} articles...")
        
        if not self.ai_deduplicator.enabled:
            # Fall back to traditional method
            unique_articles = self.remove_duplicates_traditional(articles)
            print(f"✓ Traditional: Removed {len(articles) - len(unique_articles)} duplicates")
            print(f"✓ {len(unique_articles)} unique articles remaining\n")
            return unique_articles
        
        # AI-powered deduplication
        print("🤖 Using FREE AI-powered deduplication (HuggingFace)...")
        
        # Process in smaller batches for free API
        batch_size = 15
        all_to_remove = set()
        
        for i in range(0, len(articles), batch_size):
            batch = articles[i:i + batch_size]
            print(f"   Analyzing batch {i//batch_size + 1} ({len(batch)} articles)...")
            
            duplicate_indices = self.ai_deduplicator.check_duplicates_batch(batch)
            
            # Convert batch indices to global indices
            global_indices = [i + idx for idx in duplicate_indices]
            all_to_remove.update(global_indices)
            
            if duplicate_indices:
                print(f"   Found {len(duplicate_indices)} duplicates in this batch")
            
            # Small delay to respect rate limits
            if i + batch_size < len(articles):
                time.sleep(1)
        
        # Remove duplicates
        unique_articles = [article for idx, article in enumerate(articles) 
                          if idx not in all_to_remove and article.get('title', '').strip()]
        
        print(f"✓ AI-powered: Removed {len(articles) - len(unique_articles)} duplicates")
        print(f"✓ {len(unique_articles)} unique articles remaining\n")
        
        return unique_articles
    
    def score_article_popularity(self, article):
        """Score article based on popularity indicators"""
        score = 0
        
        title = article.get('title', '').lower()
        description = article.get('description', '').lower()
        combined_text = title + ' ' + description
        
        # Very high impact keywords
        very_high_impact = [
            'postponed', 'cancelled', 'canceled', 'delayed', 'breaking', 'urgent',
            'results released', 'results out', 'results declared',
            'admission open', 'registration open', 'exam date announced',
            'last date', 'deadline', 'extended'
        ]
        
        for keyword in very_high_impact:
            if keyword in combined_text:
                score += 5
        
        # High impact keywords
        high_impact = [
            'iit', 'jee', 'neet', 'cuet', 'upsc', 'gate', 'cat', 'clat',
            'announced', 'declaration', 'notification', 'admit card',
            'cutoff', 'merit list', 'rank list', 'counselling',
            'seat allotment', 'all india', 'national'
        ]
        
        for keyword in high_impact:
            if keyword in combined_text:
                score += 3
        
        # Medium impact keywords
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
        print(f"🔍 Searching {len(self.search_queries)} topics...\n")
        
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
        
        # Enhanced duplicate removal (AI or traditional)
        unique_articles = self.remove_duplicates(all_articles)
        
        # Score and categorize
        print(f"📊 Scoring and categorizing articles...\n")
        for article in unique_articles:
            article['popularity_score'] = self.score_article_popularity(article)
            article['category'] = NewsAnalyzer.categorize_article(article)
            article['important_dates'] = NewsAnalyzer.get_important_dates(article)
        
        # Sort by popularity
        unique_articles.sort(key=lambda x: x['popularity_score'], reverse=True)
        
        # Take top 30
        top_articles = unique_articles[:30]
        
        print(f"✓ Selected {len(top_articles)} HOT & TRENDING articles\n")
        return top_articles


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
    
    def create_category_section(self, category_name, articles):
        """Create HTML for a category section"""
        # Category color schemes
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
        
        html = f"""
        <div style="margin-bottom: 20px;">
            <div style="background-color: {colors['border']}; color: white; padding: 8px 14px; border-radius: 3px 3px 0 0; font-weight: 700; font-size: 12px; text-transform: uppercase; letter-spacing: 0.5px;">
                📌 {category_name} ({len(articles)})
            </div>
        """
        
        for idx, article in enumerate(articles, 1):
            title = article.get('title', 'N/A')
            link = article.get('link') or article.get('url') or '#'
            query = article.get('search_query', 'General')
            score = article.get('popularity_score', 0)
            important_dates = article.get('important_dates')
            source = article.get('source', 'Unknown Source')
            
            # Importance badge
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
            
            date_info = ""
            if important_dates:
                date_info = f'<div style="margin: 4px 0 0 0; color: #e74c3c; font-size: 10px; font-weight: 600;">📅 {", ".join(important_dates[:2])}</div>'
            
            html += f"""
            <div style="padding: 12px 14px; background-color: #ffffff; border-bottom: 1px solid #e0e0e0; border-left: 3px solid {border_color}; display: flex; align-items: flex-start; gap: 10px;">
                <span style="display: inline-flex; align-items: center; justify-content: center; background-color: {badge_bg}; color: {badge_color}; width: 24px; height: 24px; min-width: 24px; border-radius: 2px; font-weight: 700; font-size: 11px; flex-shrink: 0;">{idx}</span>
                
                <div style="flex: 1; min-width: 0;">
                    <div style="display: flex; gap: 5px; flex-wrap: wrap; margin-bottom: 4px;">
                        <span style="background-color: {badge_bg}; color: {badge_color}; padding: 1px 6px; border-radius: 2px; font-size: 9px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.3px; white-space: nowrap;">{importance}</span>
                        <span style="background-color: #e3f2fd; color: #1565c0; padding: 1px 6px; border-radius: 2px; font-size: 8px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.2px;">📰 {source[:30]}</span>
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
    
    def create_email_body(self, articles, search_queries):
        """Create HTML email body with categorized news and statistics"""
        current_time = datetime.now()
        
        # Organize by category
        categories = self.organize_by_category(articles)
        
        # Count by category
        counts = {cat: len(categories.get(cat, [])) for cat in ARTICLE_CATEGORIES.keys()}
        counts['Miscellaneous'] = len(categories.get('Miscellaneous', []))
        
        html = f"""
        <html>
            <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; line-height: 1.5; color: #333; background-color: #f5f5f5; padding: 15px; margin: 0;">
                <div style="max-width: 750px; margin: 0 auto; background-color: white; border-radius: 6px; overflow: hidden; box-shadow: 0 1px 8px rgba(0,0,0,0.1);">
                    
                    <!-- Header -->
                    <div style="background: linear-gradient(135deg, #001a4d 0%, #003d99 100%); color: white; padding: 20px; text-align: center;">
                        <h1 style="margin: 0; font-size: 18px; font-weight: 700; letter-spacing: -0.3px;">📰 Daily News Digest</h1>
                        <p style="margin: 6px 0 0 0; font-size: 11px; opacity: 0.85;">{current_time.strftime('%B %d, %Y')}</p>
                    </div>
                    
                    <!-- Stats -->
                    <div style="background-color: #fafafa; padding: 16px 20px; border-bottom: 1px solid #e0e0e0;">
                        <div style="display: flex; gap: 10px; justify-content: space-around; flex-wrap: wrap;">
        """
        
        # Stats for each category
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
                    
                    <!-- Content -->
                    <div style="padding: 20px;">
        """
        
        # Category order
        category_order = list(ARTICLE_CATEGORIES.keys()) + ['Miscellaneous']
        
        for cat in category_order:
            if cat in categories and categories[cat]:
                html += self.create_category_section(cat, categories[cat])
        
        html += """
                    </div>
                    
                    <!-- Footer -->
                    <div style="background-color: #fafafa; padding: 15px 20px; text-align: center; border-top: 1px solid #e0e0e0;">
                        <p style="font-size: 10px; color: #757575; margin: 0;">
                            Daily education & college news • Curated with FREE AI-powered deduplication
                        </p>
                    </div>
                </div>
            </body>
        </html>
        """
        return html
    
    def send_email(self, recipient_emails, articles, search_queries):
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
                
                html = self.create_email_body(articles, search_queries)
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
            config.get('newsapi_key'),
            config.get('huggingface_api_key')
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
        
        articles = self.gatherer.get_news()
        
        if articles:
            self.sender.send_email(
                self.config['recipient_emails'],
                articles,
                self.config['search_queries']
            )
        else:
            print("✗ No hot/trending articles found to send.")
    
    def schedule_daily(self, time_str='09:00'):
        """Schedule news delivery at specific time"""
        print(f"\n{'='*70}")
        print(f"✓ Advanced News Scheduler Started!")
        print(f"{'='*70}")
        print(f"Time: {time_str} daily")
        print(f"Recipients: {', '.join(self.config['recipient_emails'])}")
        print(f"Topics: {len(self.config['search_queries'])} search queries")
        print(f"Mode: 30 HOT & TRENDING articles from last 24 hours")
        print(f"Features: FREE AI Deduplication • Source Display • 5 Categories")
        print(f"Categories: {', '.join(ARTICLE_CATEGORIES.keys())}")
        print(f"{'='*70}")
        print("Press Ctrl+C to stop.\n")
        
        schedule.every().day.at(time_str).do(self.send_news)
        
        while True:
            schedule.run_pending()
            time.sleep(60)
    
    def send_now(self):
        """Send news immediately"""
        print("\n🚀 Sending FREE AI-Enhanced Daily Digest immediately for testing...")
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
    # scheduler.schedule_daily(time_str='09:00')  # Send at 9 AM daily