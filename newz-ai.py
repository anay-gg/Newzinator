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
import numpy as np

# AI/ML imports
try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    print("⚠️  google-generativeai not installed. AI deduplication will be disabled.")
    print("   Install with: pip install google-generativeai")

# Load environment variables
load_dotenv()

# Configuration
CONFIG = {
    'sender_email': os.getenv('SENDER_EMAIL'),
    'sender_password': os.getenv('SENDER_PASSWORD'),
    'recipient_emails': os.getenv('RECIPIENT_EMAILS', '').split(','),
    'newsapi_key': os.getenv('NEWSAPI_KEY'),
    'gemini_api_key': os.getenv('GEMINI_API_KEY'),  # AI deduplication
    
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
        
        # Fees & Scholarships - Comprehensive Coverage
        # Fee Changes & Hikes
        'college fee hike', 'university fee increase', 'tuition fee revised',
        'fee structure change', 'college fees 2024', 'university fees 2025',
        'hostel fee increase', 'mess fee hike', 'college charges revised',
        'fee increase notification', 'fee hike protest', 'annual fee increase',
        'semester fee revised', 'course fee changed', 'program fee update',
        'IIT fee increase', 'NIT fee hike', 'central university fees',
        'state university fee', 'deemed university fees', 'private college fees',
        'engineering college fees', 'medical college fees', 'MBA fees revised',
        'law college fees', 'BTech fees', 'MBBS fees changed',

        # Fee Regulations & Policies
        'UGC fee regulation', 'AICTE fee guidelines', 'fee cap colleges',
        'fee regulation committee', 'fee fixation committee', 'fee structure approved',
        'government fee policy', 'fee control order', 'fee ceiling fixed',
        'maximum fee limit', 'fee regulatory authority', 'fee rationalization',
        'autonomous college fees', 'affiliated college fees', 'fee structure notified',
        'DTE fee structure', 'AICTE fee norms', 'UGC fee norms',
        'self-financed college fees', 'private university fees', 'aided college fees',
        'unaided college fees', 'government college fees', 'public university fees',
        'management quota fees', 'NRI quota fees', 'NRI seat fees',
        'fee waiver announcement', 'fee concession', 'fee reimbursement',
        'fee refund policy', 'fee payment deadline', 'installment fee payment',

        # Scholarships - Government
        'scholarship announcement', 'scholarship extended', 'new scholarship scheme',
        'scholarship last date', 'scholarship deadline', 'merit scholarship India',
        'government scholarship', 'minority scholarship', 'SC ST scholarship',
        'OBC scholarship', 'EWS scholarship', 'girl student scholarship',
        'national scholarship', 'state scholarship', 'central scholarship',
        'post matric scholarship', 'pre matric scholarship', 'scholarship portal',
        'NSP scholarship', 'scholarship application', 'scholarship eligibility',
        'scholarship criteria changed', 'scholarship amount increased',
        'scholarship renewal', 'scholarship disbursement', 'scholarship released',
        'PM scholarship', 'CM scholarship', 'chief minister scholarship',
        'scholarship for minorities', 'scholarship for girls', 'disabled student scholarship',

        # Scholarships - Specific Schemes
        'INSPIRE scholarship', 'PMSS scholarship', 'PMSSS scholarship',
        'MCM scholarship', 'Maulana Azad scholarship', 'Begum Hazrat Mahal scholarship',
        'merit cum means scholarship', 'top class education scholarship',
        'AICTE scholarship', 'UGC scholarship', 'CSIR scholarship',
        'DST scholarship', 'KVPY scholarship', 'JRF fellowship',
        'GATE scholarship', 'INSPIRE fellowship', 'research fellowship',

        # Financial Aid & Loans
        'education loan new scheme', 'student loan policy', 'education loan interest rate',
        'education loan subsidy', 'interest free loan', 'bank education loan',
        'education loan limit', 'padho pardesh scheme', 'vidya lakshmi portal',
        'NBFC education loan', 'collateral free loan', 'loan moratorium period',
        'fellowship announced', 'stipend increased', 'financial aid college',
        'student welfare scheme', 'freeship scheme', 'tuition fee waiver',
        'scholarship eligibility changed', 'scholarship policy changed',
        'scholarship guidelines revised', 'scholarship income limit',
        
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
        # Fee related
        'fee', 'fees', 'tuition', 'cost', 'charges', 'payment', 'expenditure',
        'fee hike', 'fee increase', 'fee revised', 'fee changed', 'fee structure',
        'fee notification', 'fee fixed', 'fee approved', 'fee reduced',
        'hostel fee', 'mess fee', 'semester fee', 'annual fee', 'course fee',
        'admission fee', 'registration fee', 'examination fee', 'library fee',
        'fee regulation', 'fee policy', 'fee guidelines', 'fee norms',
        'fee ceiling', 'fee cap', 'fee limit', 'maximum fee', 'minimum fee',
        'fee committee', 'fee fixation', 'fee rationalization',
        'fee waiver', 'fee concession', 'fee refund', 'fee reimbursement',
        'management quota fee', 'nri quota fee', 'self finance',
        'private university fee', 'government college fee', 'aided', 'unaided',

        # Scholarship related
        'scholarship', 'scholarships', 'scholar', 'fellowship', 'fellowships',
        'stipend', 'grant', 'financial aid', 'financial assistance',
        'scholarship announced', 'scholarship extended', 'scholarship deadline',
        'scholarship eligibility', 'scholarship criteria', 'scholarship amount',
        'scholarship scheme', 'scholarship portal', 'scholarship application',
        'scholarship renewal', 'scholarship disbursement', 'scholarship released',
        'merit scholarship', 'need based', 'means scholarship',
        'government scholarship', 'central scholarship', 'state scholarship',
        'minority scholarship', 'sc st scholarship', 'obc scholarship',
        'ews scholarship', 'girl scholarship', 'women scholarship',
        'post matric', 'pre matric', 'post graduate scholarship',
        'phd scholarship', 'research fellowship', 'jrf', 'srf',
        'inspire', 'pmss', 'pmsss', 'mcm', 'kvpy', 'gate scholarship',
        'ugc scholarship', 'aicte scholarship', 'csir fellowship',
        'national scholarship', 'scholarship policy', 'scholarship guidelines',

        # Loan related
        'education loan', 'student loan', 'loan', 'borrowing',
        'loan scheme', 'loan policy', 'loan interest', 'loan subsidy',
        'interest free', 'collateral free', 'loan moratorium',
        'vidya lakshmi', 'padho pardesh', 'bank loan', 'nbfc loan',
        'loan eligibility', 'loan limit', 'loan amount'
    ],
    
    'Policy & News': [
        'policy', 'news', 'update', 'announcement', 'notification', 'circular',
        'nep', 'ugc', 'aicte', 'mci', 'ministry', 'government', 'order',
        'guidelines', 'regulations', 'amendment', 'new rule', 'change'
    ]
}


class AIDeduplicator:
    """AI-powered deduplication using Google Gemini embeddings"""

    def __init__(self, api_key=None):
        self.api_key = api_key
        self.enabled = False

        if GENAI_AVAILABLE and api_key and api_key != 'your_gemini_api_key':
            try:
                genai.configure(api_key=api_key)
                self.model = genai.GenerativeModel('gemini-2.5-flash')
                self.enabled = True
                print("✓ AI Deduplication enabled (Google Gemini 2.5 Flash)")
            except Exception as e:
                print(f"⚠️  Failed to initialize Gemini: {e}")
                print("   Falling back to rule-based deduplication")
                self.enabled = False
        else:
            if not GENAI_AVAILABLE:
                print("⚠️  AI Deduplication disabled: google-generativeai not installed")
            elif not api_key or api_key == 'your_gemini_api_key':
                print("⚠️  AI Deduplication disabled: No valid GEMINI_API_KEY in .env")
            print("   Using rule-based deduplication only")

    def get_article_text(self, article):
        """Get combined text for embedding"""
        title = article.get('title', '')
        description = article.get('description', '')
        return f"{title} {description}".strip()

    def deduplicate_batch(self, articles):
        """
        Optimized batch deduplication using a single Gemini API call.
        Uses a data engineer persona to identify and remove duplicates efficiently.
        """
        if not self.enabled or not articles:
            return articles

        try:
            # Prepare articles list for the prompt
            articles_text = ""
            for idx, article in enumerate(articles, 1):
                title = article.get('title', 'N/A')
                description = article.get('description', 'N/A')
                articles_text += f"\n[{idx}] Title: {title}\n    Description: {description}\n"

            # Create optimized prompt with data engineer persona
            prompt = f"""You are an expert data engineer specializing in news deduplication. Your job is to identify and remove duplicate news articles efficiently.

I have {len(articles)} news articles below. Many of them might be reporting the SAME story/event with different wording, from different sources, or with slightly different details.

Your task:
1. Identify which articles are about the SAME news story/event (duplicates)
2. When duplicates are found, keep only ONE article (preferably the most informative one)
3. Return the list of article numbers to KEEP (not duplicates)

Consider articles as duplicates if they:
- Report the same event/news (even with different wording)
- Cover the same exam result, admission notification, or deadline
- Discuss the same policy change or announcement
- Are about the same ranking, placement, or fee structure

Articles:
{articles_text}

Instructions:
- Respond with ONLY the comma-separated list of article numbers to KEEP
- Example response format: 1,3,5,7,9,12,15
- Do NOT include explanations, just the numbers
- If all articles are unique, return all numbers: 1,2,3,4,...

Article numbers to KEEP:"""

            # Make single API call
            response = self.model.generate_content(prompt)
            result_text = response.text.strip()

            # Parse the response to get indices to keep
            try:
                indices_to_keep = [int(x.strip()) for x in result_text.split(',')]

                # Validate indices
                valid_indices = [i for i in indices_to_keep if 1 <= i <= len(articles)]

                if not valid_indices:
                    print("   ⚠️ AI returned invalid indices, keeping all articles")
                    return articles

                # Return only the articles at the specified indices
                unique_articles = [articles[i-1] for i in valid_indices]
                duplicates_removed = len(articles) - len(unique_articles)

                print(f"   ✓ AI batch deduplication: {duplicates_removed} duplicates removed")
                print(f"   ✓ Kept {len(unique_articles)} unique articles")

                return unique_articles

            except ValueError as e:
                print(f"   ⚠️ Failed to parse AI response: {result_text[:100]}")
                print(f"   ⚠️ Error: {e}")
                print("   ⚠️ Keeping all articles")
                return articles

        except Exception as e:
            print(f"   ⚠️ AI batch deduplication failed: {e}")
            return articles

    def remove_duplicates_ai(self, articles, rule_based_deduplicator):
        """
        Optimized AI-powered deduplication using batch processing.
        Makes a SINGLE API call instead of N^2 calls for better efficiency.
        """
        if not self.enabled:
            print("   AI deduplication not available, using rule-based only")
            return rule_based_deduplicator(articles)

        print(f"\n🤖 AI-Powered Batch Deduplication using Google Gemini...")
        print(f"   Processing {len(articles)} articles with OPTIMIZED single-prompt approach...")

        # First pass: Rule-based deduplication (faster, removes obvious duplicates)
        print("   Step 1: Rule-based deduplication (quick pass)...")
        unique_articles = rule_based_deduplicator(articles)
        initial_count = len(articles)
        after_rules = len(unique_articles)
        print(f"   ✓ After rule-based: {after_rules} articles ({initial_count - after_rules} obvious duplicates removed)")

        # Second pass: AI batch deduplication (single API call)
        print(f"   Step 2: AI batch semantic deduplication (1 API call for all {after_rules} articles)...")

        # Split into batches if too many articles (to avoid token limits)
        batch_size = 50  # Process up to 50 articles per API call
        final_unique = []

        for i in range(0, len(unique_articles), batch_size):
            batch = unique_articles[i:i+batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (len(unique_articles) + batch_size - 1) // batch_size

            if total_batches > 1:
                print(f"   Processing batch {batch_num}/{total_batches} ({len(batch)} articles)...")

            # Use optimized batch deduplication
            batch_unique = self.deduplicate_batch(batch)
            final_unique.extend(batch_unique)

        duplicates_removed = after_rules - len(final_unique)
        total_removed = initial_count - len(final_unique)

        print(f"\n✓ AI batch deduplication complete!")
        print(f"   • Rule-based removed: {initial_count - after_rules} duplicates")
        print(f"   • AI removed: {duplicates_removed} semantic duplicates")
        print(f"   • Total removed: {total_removed} duplicates")
        print(f"   • Final unique articles: {len(final_unique)}")
        print(f"   • API calls made: {total_batches} (vs {after_rules * (after_rules-1) // 2} with old approach)\n")

        return final_unique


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

    def __init__(self, search_queries, newsapi_key=None, gemini_api_key=None):
        self.search_queries = search_queries
        self.newsapi_key = newsapi_key
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        # Initialize AI deduplicator
        self.ai_deduplicator = AIDeduplicator(gemini_api_key)
    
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
                        
                        articles.append({
                            'title': title,
                            'description': description,
                            'link': link,
                            'source': 'Google News',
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
    
    def remove_duplicates_rule_based(self, articles):
        """Rule-based duplicate detection (fallback method)"""
        unique_articles = []

        print(f"\n🔍 Removing duplicates from {len(articles)} articles...")

        for article in articles:
            # Skip articles with empty titles
            if not article.get('title', '').strip():
                continue

            # Check against all already-added unique articles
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
        """Remove duplicate articles using AI + rule-based detection"""
        # Use AI deduplication if available, otherwise fall back to rule-based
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

        # Group articles by category
        for article in unique_articles:
            category_articles[article['category']].append(article)

        # Create two separate lists: top articles and extended articles
        top_articles = []  # Top 5 per category for main section
        extended_articles = []  # Articles 6+ per category for clipped section
        top_per_category = 5
        extended_per_category = 15  # Articles 6-20 per category

        print(f"📋 Separating articles: Top {top_per_category} per category + Extended articles...\n")

        # Process each category
        for category_name in ARTICLE_CATEGORIES.keys():
            if category_name in category_articles:
                articles_in_cat = category_articles[category_name]
                # Sort by score within category
                articles_in_cat.sort(key=lambda x: x['popularity_score'], reverse=True)

                # Top 5 for main section
                top_5 = articles_in_cat[:top_per_category]
                top_articles.extend(top_5)

                # Articles 6+ for extended section
                extended = articles_in_cat[top_per_category:top_per_category + extended_per_category]
                extended_articles.extend(extended)

                print(f"   ✓ {category_name}: {len(top_5)} top + {len(extended)} extended articles")

        # Sort both lists by popularity for better presentation
        top_articles.sort(key=lambda x: x['popularity_score'], reverse=True)
        extended_articles.sort(key=lambda x: x['popularity_score'], reverse=True)

        # Print final statistics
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

        # Return both lists as a dictionary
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

            # Get source information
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
    
    def create_email_body(self, articles_data, search_queries):
        """Create HTML email body with categorized news and statistics"""
        current_time = datetime.now()

        # Extract top and extended articles
        top_articles = articles_data.get('top', [])
        extended_articles = articles_data.get('extended', [])

        # Organize by category
        top_categories = self.organize_by_category(top_articles)
        extended_categories = self.organize_by_category(extended_articles)

        # Count by category (only top articles for stats display)
        counts = {cat: len(top_categories.get(cat, [])) for cat in ARTICLE_CATEGORIES.keys()}
        counts['Miscellaneous'] = len(top_categories.get('Miscellaneous', []))
        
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
                    
                    <!-- Content - TOP 5 ARTICLES PER CATEGORY -->
                    <div style="padding: 20px;">
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 12px 16px; border-radius: 6px; margin-bottom: 20px; text-align: center;">
                            <h2 style="margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.5px;">⭐ TOP 5 ARTICLES PER CATEGORY</h2>
                            <p style="margin: 4px 0 0 0; font-size: 11px; opacity: 0.9;">Most important and trending news</p>
                        </div>
        """

        # Category order
        category_order = list(ARTICLE_CATEGORIES.keys()) + ['Miscellaneous']

        # Render TOP articles
        for cat in category_order:
            if cat in top_categories and top_categories[cat]:
                html += self.create_category_section(cat, top_categories[cat])

        html += """
                    </div>
        """

        # Add extended articles section if available
        if extended_articles:
            # Add padding content to ensure 102KB threshold for Gmail clipping
            # Each repetition adds ~2KB, repeat 15 times to add ~30KB padding
            padding_content = """
                    <!-- Padding for Gmail clipping -->
                    <div style="height: 1px; overflow: hidden; opacity: 0;">
            """
            # Add invisible padding text (repeated Lorem ipsum to increase size)
            lorem = "Lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. " * 200
            padding_content += f"<p>{lorem}</p>" * 15
            padding_content += """
                    </div>
            """
            html += padding_content

            # Extended articles section
            html += """
                    <!-- Extended Articles Section (Appears in "View Entire Message") -->
                    <div style="padding: 20px; border-top: 3px solid #e0e0e0;">
                        <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); color: white; padding: 12px 16px; border-radius: 6px; margin-bottom: 20px; text-align: center;">
                            <h2 style="margin: 0; font-size: 16px; font-weight: 700; letter-spacing: 0.5px;">📰 MORE ESSENTIAL NEWS</h2>
                            <p style="margin: 4px 0 0 0; font-size: 11px; opacity: 0.9;">Additional important articles by category</p>
                        </div>
            """

            # Render EXTENDED articles
            for cat in category_order:
                if cat in extended_categories and extended_categories[cat]:
                    html += self.create_category_section(cat, extended_categories[cat])

            html += """
                    </div>
            """

        html += """
                    <!-- Footer -->
                    <div style="background-color: #fafafa; padding: 15px 20px; text-align: center; border-top: 1px solid #e0e0e0;">
                        <p style="font-size: 10px; color: #757575; margin: 0;">
                            Daily education & college news • Curated and categorized for you
                        </p>
                    </div>
                </div>
            </body>
        </html>
        """
        return html
    
    def send_email(self, recipient_emails, articles_data, search_queries):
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

                html = self.create_email_body(articles_data, search_queries)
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
            config.get('gemini_api_key')  # AI deduplication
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
                articles_data,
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
        print(f"Mode: Up to 50 HOT & TRENDING articles from last 24 hours")
        print(f"Features: 5 Smart Categories • Min 5 per Category • Enhanced Deduplication • Date Extraction")
        print(f"Categories: {', '.join(ARTICLE_CATEGORIES.keys())}")
        print(f"{'='*70}")
        print("Press Ctrl+C to stop.\n")
        
        schedule.every().day.at(time_str).do(self.send_news)
        
        while True:
            schedule.run_pending()
            time.sleep(60)
    
    def send_now(self):
        """Send news immediately"""
        print("\n🚀 Sending ADVANCED Daily Digest immediately for testing...")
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