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

    # DYNAMIC Search Queries - Focus on CHANGES, EVENTS & ANNOUNCEMENTS
    'search_queries': [
        # Major Exams - Results & Changes
        'IIT JEE results', 'NEET results', 'CUET examination', 'JEE Advanced', 'JEE Main',
        'GATE exam', 'CAT exam', 'CLAT exam', 'UPSC examination',

        # Universities & Admissions
        'Delhi University admissions', 'Mumbai University', 'Bangalore University',
        'college admissions India', 'university admissions', 'entrance exam',

        # Rankings - DYNAMIC CHANGES & ANNOUNCEMENTS (Enhanced Focus)
        'NIRF ranking 2024 announced', 'NIRF ranking 2025 announced', 'NIRF ranking released',
        'NIRF ranking change', 'college ranking improved', 'college ranking dropped',
        'university ranking changed', 'IIT ranking change', 'NIT ranking update',
        'IIIT ranking announced', 'management college ranking', 'engineering college ranking announced',
        'medical college ranking changed', 'law college ranking', 'architecture college ranking',
        'QS ranking India', 'THE ranking India', 'Times Higher Education ranking',
        'QS World University Rankings India', 'NIRF India Rankings',
        'college moved up ranking', 'college moved down ranking', 'ranking improvement',
        'ranking methodology changed', 'NIRF parameter changed', 'NIRF score',
        'university accreditation upgraded', 'NAAC grade improved', 'NBA accreditation',
        'A++ rating NIRF', 'top performer NIRF', 'NIRF innovation ranking',
        'NIRF research ranking', 'NIRF pharmacy ranking', 'NIRF dental ranking',
        'NIRF overall ranking', 'NIRF engineering ranking', 'NIRF management ranking',
        'NIRF medical ranking', 'NIRF law ranking', 'NIRF architecture ranking',
        'NIRF university ranking', 'state university ranking', 'private university ranking',

        # Placements - SPECIFIC DRIVES & RECORDS (Enhanced Focus)
        'IIT placement drive', 'NIT placement drive', 'IIIT placement drive',
        'IIT Bombay placement', 'IIT Delhi placement', 'IIT Madras placement',
        'IIT Kanpur placement', 'IIT Kharagpur placement', 'IIT Roorkee placement',
        'NIT Trichy placement', 'NIT Surathkal placement', 'NIT Warangal placement',
        'BITS Pilani placement', 'VIT placement', 'DTU placement', 'NSUT placement',
        'IIM placement drive', 'IIM Ahmedabad placement', 'IIM Bangalore placement',
        'IIM Calcutta placement', 'XLRI placement', 'FMS Delhi placement',
        'AIIMS placement', 'JIPMER placement', 'medical college placement',
        'placement record broken', 'highest package offered', 'crore package',
        'international placement', 'dream offer', 'super dream offer',
        'placement season', 'campus recruitment record', 'placement statistics released',
        'average package increased', 'median package', 'placement percentage',
        '100% placement achieved', 'placement report released', 'placement success',
        'top recruiter', 'mass recruiter', 'new recruiter', 'placement coordinator',
        'pre-placement offer', 'PPO', 'day one placement', 'slot one placement',
        'tech company placement', 'consulting placement', 'core company placement',
        'IT placement', 'software placement', 'data science placement',
        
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

        # Fee Regulations & Policies (ENHANCED)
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

        # Online & Distance Education Fees
        'online degree fees', 'distance education fees', 'IGNOU fees',
        'online MBA fees', 'distance learning cost', 'virtual university fees',
        'SWAYAM fees', 'NPTEL fees', 'online certification fees',

        # Emerging Courses & Skills
        'data science course fees', 'AI ML course fees', 'cyber security fees',
        'digital marketing fees', 'coding bootcamp fees', 'upskilling course fees',
        'skill development fees', 'vocational training fees',

        # State-specific Fees
        'Maharashtra college fees', 'Karnataka college fees', 'Tamil Nadu fees',
        'Delhi college fees', 'UP college fees', 'Bangalore fees',
        'Mumbai college fees', 'Pune fees', 'Hyderabad college fees',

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

        # Scholarships - Specific Schemes (ENHANCED)
        'INSPIRE scholarship', 'PMSS scholarship', 'PMSSS scholarship',
        'MCM scholarship', 'Maulana Azad scholarship', 'Begum Hazrat Mahal scholarship',
        'merit cum means scholarship', 'top class education scholarship',
        'AICTE scholarship', 'UGC scholarship', 'CSIR scholarship',
        'DST scholarship', 'KVPY scholarship', 'JRF fellowship',
        'GATE scholarship', 'INSPIRE fellowship', 'research fellowship',

        # State-specific Scholarships
        'Maharashtra scholarship', 'Karnataka scholarship', 'Tamil Nadu scholarship',
        'UP scholarship', 'Bihar scholarship', 'MP scholarship',
        'West Bengal scholarship', 'Kerala scholarship', 'Rajasthan scholarship',
        'Swami Vivekananda scholarship', 'Kanyashree scholarship', 'Sitaram Jindal scholarship',
        'Kalyan scholarship', 'Mysy scholarship', 'Vidyasiri scholarship',

        # Private & Corporate Scholarships
        'Tata scholarship', 'Reliance scholarship', 'Infosys scholarship',
        'TCS scholarship', 'Wipro scholarship', 'Google scholarship',
        'Microsoft scholarship', 'Adobe scholarship', 'Amazon scholarship',
        'Buddy4Study scholarship', 'Buddy scholarship', 'private scholarship India',

        # Professional Course Scholarships
        'engineering scholarship', 'medical scholarship', 'MBA scholarship',
        'law scholarship', 'pharmacy scholarship', 'architecture scholarship',
        'nursing scholarship', 'paramedical scholarship', 'ITI scholarship',
        'polytechnic scholarship', 'diploma scholarship',

        # International & Study Abroad
        'study abroad scholarship', 'foreign scholarship India',
        'Commonwealth scholarship', 'Fulbright scholarship India',
        'Chevening scholarship', 'DAAD scholarship', 'Erasmus scholarship',

        # Financial Aid & Loans
        'education loan new scheme', 'student loan policy', 'education loan interest rate',
        'education loan subsidy', 'interest free loan', 'bank education loan',
        'education loan limit', 'padho pardesh scheme', 'vidya lakshmi portal',
        'NBFC education loan', 'collateral free loan', 'loan moratorium period',
        'fellowship announced', 'stipend increased', 'financial aid college',
        'student welfare scheme', 'freeship scheme', 'tuition fee waiver',
        'scholarship eligibility changed', 'scholarship policy changed',
        'scholarship guidelines revised', 'scholarship income limit',
        
        # Cutoff Marks - COMPREHENSIVE Coverage (NEW & ENHANCED)
        # General Cutoff
        'cutoff marks announced', 'cutoff released', 'cutoff declared',
        'cutoff 2024', 'cutoff 2025', 'expected cutoff', 'previous year cutoff',
        'cutoff increased', 'cutoff decreased', 'cutoff trends', 'opening closing cutoff',
        'category wise cutoff', 'general category cutoff', 'OBC cutoff', 'SC ST cutoff',
        'EWS cutoff', 'minority cutoff', 'pwd cutoff', 'defence cutoff',

        # Exam-specific Cutoffs
        'JEE Main cutoff', 'JEE Advanced cutoff', 'NEET cutoff', 'NEET UG cutoff',
        'CUET cutoff', 'GATE cutoff', 'CAT cutoff', 'CLAT cutoff',
        'MHT CET cutoff', 'KCET cutoff', 'WBJEE cutoff', 'TS EAMCET cutoff',
        'AP EAMCET cutoff', 'BITSAT cutoff', 'VITEEE cutoff', 'SRMJEEE cutoff',
        'COMEDK cutoff', 'KEAM cutoff', 'GUJCET cutoff', 'UPSEE cutoff',

        # College-specific Cutoffs
        'IIT cutoff', 'NIT cutoff', 'IIIT cutoff', 'AIIMS cutoff',
        'IIT Delhi cutoff', 'IIT Bombay cutoff', 'IIT Madras cutoff', 'IIT Kanpur cutoff',
        'NIT Trichy cutoff', 'NIT Surathkal cutoff', 'NIT Warangal cutoff',
        'DTU cutoff', 'NSUT cutoff', 'BITS Pilani cutoff', 'VIT cutoff',
        'Delhi University cutoff', 'DU cutoff', 'Mumbai University cutoff',
        'Pune University cutoff', 'Anna University cutoff', 'Jadavpur cutoff',

        # Branch/Course-specific Cutoffs
        'CSE cutoff', 'computer science cutoff', 'mechanical cutoff',
        'electrical cutoff', 'civil engineering cutoff', 'ECE cutoff',
        'MBBS cutoff', 'BDS cutoff', 'BAMS cutoff', 'BHMS cutoff',
        'MBA cutoff', 'BBA cutoff', 'BCA cutoff', 'LLB cutoff',
        'B.Tech cutoff', 'B.Arch cutoff', 'B.Pharm cutoff',

        # Round-wise Cutoffs
        'first round cutoff', 'second round cutoff', 'third round cutoff',
        'final cutoff', 'spot round cutoff', 'mop up round cutoff',
        'JoSAA cutoff', 'CSAB cutoff', 'state quota cutoff', 'all india quota cutoff',
        'home state cutoff', 'other state cutoff', 'management quota cutoff',

        # State/Regional Cutoffs
        'Maharashtra cutoff', 'Karnataka cutoff', 'Tamil Nadu cutoff',
        'Uttar Pradesh cutoff', 'Rajasthan cutoff', 'Gujarat cutoff',
        'West Bengal cutoff', 'Kerala cutoff', 'Telangana cutoff', 'Andhra Pradesh cutoff',

        # Counselling & Seats
        'college counselling', 'seat allotment', 'admission counselling',
        'merit list colleges', 'rank vs college', 'seat matrix',
        'counselling schedule', 'choice filling', 'seat acceptance',
        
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
        'merit list', 'choice filling', 'seat acceptance', 'seat matrix',
        # Cutoffs (ENHANCED)
        'cutoff', 'cut off', 'cutoff marks', 'cutoff announced', 'cutoff released',
        'cutoff declared', 'expected cutoff', 'opening cutoff', 'closing cutoff',
        'category cutoff', 'round cutoff', 'josaa', 'csab',
        'rank vs college', 'rank predictor', 'college predictor'
    ],
    
    'Results & Declarations': [
        'results', 'declared', 'announced', 'declaration', 'result out',
        'results out', 'rank list', 'admit card', 'answer key', 'scorecard',
        'marks', 'qualifying', 'qualified', 'toppers', 'topper'
    ],
    
    'Placements & Rankings': [
        # Placements - Dynamic Events
        'placement', 'placed', 'recruitment', 'recruiter', 'job', 'salary',
        'offer', 'placement drive', 'campus placement', 'highest package',
        'average package', 'placement record', 'hiring', 'package offered',
        'crore package', 'lakh package', 'international placement',
        'dream offer', 'super dream', 'placement season', 'placement report',
        'placement statistics', 'placement percentage', '100% placement',
        'placement success', 'recruiter', 'ppo', 'pre-placement',
        'day one', 'slot one', 'placement coordinator',

        # Rankings - Dynamic Changes & Announcements
        'ranking announced', 'ranking released', 'ranking change',
        'ranking improved', 'ranking dropped', 'moved up', 'moved down',
        'nirf ranking', 'nirf 2024', 'nirf 2025', 'nirf score',
        'qs ranking', 'the ranking', 'times higher education',
        'ranking methodology', 'accreditation upgraded', 'naac grade',
        'nba accreditation', 'a++ rating', 'top performer',
        'innovation ranking', 'research ranking', 'overall ranking',
        'university ranking', 'college ranking', 'institute ranking',
        # Exclude generic "best" and "top" unless paired with change indicators
        'ranking update', 'new ranking', 'latest ranking'
    ],
    
    'Fees & Scholarships': [
        # Fee related (ENHANCED)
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
        'online degree fee', 'distance education fee', 'ignou', 'swayam',
        'bootcamp fee', 'vocational fee', 'skill development',

        # Scholarship related (ENHANCED)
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
        'tata scholarship', 'reliance scholarship', 'infosys scholarship',
        'buddy4study', 'kanyashree', 'swami vivekananda', 'mysy',
        'fulbright', 'chevening', 'commonwealth scholarship', 'daad',
        'corporate scholarship', 'private scholarship', 'nsp', 'nsp portal',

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
            'last date', 'deadline', 'extended',
            # Enhanced: Cutoff, Scholarship & Fee announcements
            'cutoff announced', 'cutoff released', 'cutoff declared',
            'scholarship announced', 'scholarship released', 'new scholarship',
            'fee hike', 'fee increase', 'fee reduced', 'fee waiver',
            # NEW: Dynamic Rankings & Placements (Very High Priority)
            'nirf ranking announced', 'nirf ranking released', 'nirf 2024', 'nirf 2025',
            'ranking change', 'ranking improved', 'ranking dropped',
            'moved up ranking', 'moved down ranking',
            'placement record', 'highest package', 'crore package',
            'placement drive', 'placement report released', '100% placement',
            'placement statistics', 'record package', 'international offer',
        ]

        for keyword in very_high_impact:
            if keyword in combined_text:
                score += 5

        high_impact = [
            'iit', 'jee', 'neet', 'cuet', 'upsc', 'gate', 'cat', 'clat',
            'announced', 'declaration', 'notification', 'admit card',
            'cutoff', 'merit list', 'rank list', 'counselling',
            'seat allotment', 'all india', 'national',
            # Enhanced: More cutoff & scholarship terms
            'opening cutoff', 'closing cutoff', 'expected cutoff',
            'josaa', 'csab', 'scholarship deadline', 'scholarship eligibility',
            'fee structure', 'fee regulation', 'scholarship portal',
            'education loan', 'financial aid',
            # NEW: Specific Ranking & Placement Terms
            'iit bombay', 'iit delhi', 'iit madras', 'iit kanpur', 'iit kharagpur',
            'nit trichy', 'nit surathkal', 'bits pilani', 'iim ahmedabad',
            'iim bangalore', 'iim calcutta', 'qs ranking', 'the ranking',
            'naac', 'nba accreditation', 'average package', 'median package',
            'placement season', 'campus recruitment', 'dream offer',
            'placement report', 'placement statistics', 'package offered',
        ]

        for keyword in high_impact:
            if keyword in combined_text:
                score += 3

        medium_impact = [
            'exam', 'test', 'entrance', 'university', 'college',
            'course', 'admission', 'placement', 'scholarship',
            'ranking', 'nirf', 'fee', 'registration',
            # Enhanced: Additional relevant terms
            'nit', 'iiit', 'aiims', 'round cutoff', 'category cutoff',
            'state scholarship', 'private scholarship', 'fellowship',
            'tuition fee', 'hostel fee', 'loan scheme',
        ]

        for keyword in medium_impact:
            if keyword in combined_text:
                score += 2

        # PENALTY: De-prioritize generic listicle articles (e.g., "Top 10 MBA Colleges")
        # These are static content, not news about actual changes/events
        generic_listicle_patterns = [
            'top 10', 'top 20', 'top 5', 'best 10', 'best colleges',
            'top mba colleges', 'top engineering colleges', 'best btech colleges',
            'top medical colleges', 'best universities', 'top universities',
            'list of colleges', 'colleges in india', 'colleges for'
        ]

        # Check if article is a generic listicle
        is_listicle = False
        for pattern in generic_listicle_patterns:
            if pattern in title or pattern in combined_text:
                is_listicle = True
                break

        # Apply penalty UNLESS article also contains dynamic change indicators
        if is_listicle:
            dynamic_indicators = [
                'announced', 'released', 'changed', 'improved', 'dropped',
                'new', 'updated', '2024', '2025', 'latest ranking',
                'ranking change', 'nirf', 'qs ranking'
            ]

            has_dynamic = any(indicator in combined_text for indicator in dynamic_indicators)

            if not has_dynamic:
                # Heavy penalty for static listicle articles
                score -= 10

        return score

    def get_news(self):
        """Get trending/hot news from all search queries"""
        print(f"\n🔥 Fetching DYNAMIC EDUCATION NEWS - Rankings & Placements Focus")
        print(f"🎯 Focus: Ranking Changes | Placement Drives | Real Events")
        print(f"🔍 {len(self.search_queries)} dynamic search queries\n")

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
            <div style="padding: 12px 14px;
            background-color: #ffffff;
            border-bottom: 1px solid #e0e0e0;
            border-left: 3px solid {border_color};">
                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                    <tr>
                        <td width="24" style="vertical-align: middle; padding: 0;">
                            <span style="display: block;
                            text-align: center;
                            line-height: 24px;
                            background-color: {badge_bg};
                            color: {badge_color};
                            width: 24px;
                            height: 24px;
                            border-radius: 2px;
                            font-weight: 700;
                            font-size: 11px;">{idx}</span>
                        </td>
                        <td style="vertical-align: middle; padding: 0 10px;">
                            <div style="display: flex; gap: 5px; flex-wrap: wrap; margin-bottom: 4px;">
                                <span style="background-color: {badge_bg}; color: {badge_color}; padding: 1px 6px; border-radius: 2px; font-size: 9px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.3px; white-space: nowrap;">{importance}</span>
                                <span style="background-color: #e3f2fd; color: #1565c0; padding: 1px 6px; border-radius: 2px; font-size: 8px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.2px; white-space: nowrap;">📰 {source}</span>
                                <span style="background-color: #f5f5f5; color: #616161; padding: 1px 6px; border-radius: 2px; font-size: 8px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.2px;">{query[:25]}</span>
                            </div>

                            <h3 style="margin: 4px 0; color: #212121; font-size: 13px; line-height: 1.4; font-weight: 600;">{title}</h3>
                            {date_info}
                        </td>
                        <td width="50" style="vertical-align: middle; padding: 0; text-align: right;">
                            <a href="{link}" target="_blank" style="display: inline-block; height: 20px; line-height: 20px; padding: 0 8px; background-color: {colors['border']}; color: white; text-decoration: none; border-radius: 3px; font-weight: 600; font-size: 9px; text-transform: uppercase; letter-spacing: 0.2px; white-space: nowrap; text-align: center;">Read →</a>
                        </td>
                    </tr>
                </table>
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
                    <div style="background: linear-gradient(135deg, #001a4d 0%, #003d99 100%); color: white; padding: 20px; display: flex; align-items: center;">
                        <h1 style="margin: 0; font-size: 18px; font-weight: 700; letter-spacing: -0.3px;">📰 Daily News Digest</h1>
                        <p style="margin: 0 0 0 auto; font-size: 9px; opacity: 0.85; font-weight: 600; text-align: right;">{current_time.strftime('%B %d, %Y')}</p>
                    </div>

                    <!-- Content -->
                    <div style="padding: 20px;">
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
                            By FMC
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
        # Start timer
        start_time = time.time()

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

        # End timer and display elapsed time
        end_time = time.time()
        elapsed_time = end_time - start_time
        minutes = int(elapsed_time // 60)
        seconds = elapsed_time % 60

        print(f"\n{'='*70}")
        print(f"⏱️  Total execution time: {minutes} minutes {seconds:.2f} seconds")
        print(f"{'='*70}\n")

    def schedule_daily(self, time_str='09:00'):
        """Schedule news delivery at specific time"""
        print(f"\n{'='*70}")
        print(f"✓ DYNAMIC EDUCATION NEWS SCHEDULER")
        print(f"{'='*70}")
        print(f"🎯 Focus: Ranking Changes • Placement Drives • Real Events")
        print(f"Time: {time_str} daily")
        print(f"Recipients: {', '.join(self.config['recipient_emails'])}")
        print(f"Queries: {len(self.config['search_queries'])} dynamic search queries")
        print(f"Mode: Fast AI Deduplication (Local, Free, No API)")
        print(f"Filter: Auto-removes generic 'Top Colleges' listicles")
        print(f"Categories: {', '.join(ARTICLE_CATEGORIES.keys())}")
        print(f"{'='*70}")
        print("Press Ctrl+C to stop.\n")

        schedule.every().day.at(time_str).do(self.send_news)

        while True:
            schedule.run_pending()
            time.sleep(60)

    def send_now(self):
        """Send news immediately"""
        print("\n🚀 Sending DYNAMIC Education News Digest (Rankings & Placements Focus)...")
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
