import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from collections import defaultdict
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Configuration
CONFIG = {
    'sender_email': os.getenv('SENDER_EMAIL'),
    'sender_password': os.getenv('SENDER_PASSWORD'),
    'recipient_emails': os.getenv('RECIPIENT_EMAILS', '').split(','),
    'smtp_server': 'smtp.gmail.com',
    'smtp_port': 587
}

# Category definitions (same as main file)
ARTICLE_CATEGORIES = {
    'Admissions & Exams': [],
    'Results & Declarations': [],
    'Placements & Rankings': [],
    'Fees & Scholarships': [],
    'Policy & News': []
}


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
                            <div style="display: flex;
                            gap: 5px; flex-wrap: wrap;
                            margin-bottom: 4px;">
                                <span style="background-color: {badge_bg};
                                color: {badge_color};
                                padding: 1px 6px;
                                border-radius: 2px;
                                font-size: 9px;
                                font-weight: 700;
                                text-transform: uppercase;
                                letter-spacing: 0.3px;
                                white-space: nowrap;
                                ">{importance}</span>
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

        # Pass show_count=False for top articles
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

            # Pass show_count=True for extended articles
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
                msg['Subject'] = f'📰 Daily News TEST - {datetime.now().strftime("%b %d, %Y")}'
                msg['From'] = self.sender_email
                msg['To'] = recipient

                html = self.create_email_body(articles_data)
                msg.attach(MIMEText(html, 'html'))

                server.send_message(msg)
                print(f"✓ Test email sent to {recipient}")

            server.quit()
            print("✓ All test emails sent successfully!")
            return True

        except smtplib.SMTPAuthenticationError:
            print("✗ Authentication failed. Check email and app password.")
        except Exception as e:
            print(f"✗ Error sending email: {e}")

        return False


def create_mock_articles():
    """Create mock articles for testing the email layout"""

    # Top articles (5 per category)
    top_articles = [
        # Admissions & Exams
        {
            'title': 'IIT JEE Main 2025 Registration Opens - Apply Before December 31st',
            'link': 'https://example.com/article1',
            'source': 'The Indian Express',
            'search_query': 'JEE Main',
            'popularity_score': 18,
            'category': 'Admissions & Exams',
            'important_dates': ['December 31, 2024', 'January 15, 2025']
        },
        {
            'title': 'NEET UG 2025 Exam Date Announced by NTA - Check Complete Schedule',
            'link': 'https://example.com/article2',
            'source': 'Times of India',
            'search_query': 'NEET results',
            'popularity_score': 17,
            'category': 'Admissions & Exams',
            'important_dates': ['May 5, 2025']
        },
        {
            'title': 'CUET 2025 Application Process Extended Till January 10',
            'link': 'https://example.com/article3',
            'source': 'Hindustan Times',
            'search_query': 'CUET examination',
            'popularity_score': 12,
            'category': 'Admissions & Exams',
            'important_dates': None
        },
        {
            'title': 'Delhi University Admissions 2025: Important Dates and Eligibility Criteria Released',
            'link': 'https://example.com/article4',
            'source': 'NDTV Education',
            'search_query': 'Delhi University admissions',
            'popularity_score': 10,
            'category': 'Admissions & Exams',
            'important_dates': None
        },
        {
            'title': 'GATE 2025 Exam Schedule Released - Check Subject-wise Dates',
            'link': 'https://example.com/article5',
            'source': 'India Today',
            'search_query': 'GATE exam',
            'popularity_score': 9,
            'category': 'Admissions & Exams',
            'important_dates': ['February 1, 2025', 'February 16, 2025']
        },

        # Results & Declarations
        {
            'title': 'JEE Advanced 2024 Results Declared - Check Toppers List and Cutoff Marks',
            'link': 'https://example.com/article6',
            'source': 'The Hindu',
            'search_query': 'JEE Advanced',
            'popularity_score': 20,
            'category': 'Results & Declarations',
            'important_dates': None
        },
        {
            'title': 'UPSC Civil Services Mains Result 2024 Released - Download Scorecard',
            'link': 'https://example.com/article7',
            'source': 'Economic Times',
            'search_query': 'UPSC examination',
            'popularity_score': 16,
            'category': 'Results & Declarations',
            'important_dates': None
        },
        {
            'title': 'CAT 2024 Results Out: Check Percentile and Score Details',
            'link': 'https://example.com/article8',
            'source': 'Business Standard',
            'search_query': 'CAT exam',
            'popularity_score': 14,
            'category': 'Results & Declarations',
            'important_dates': None
        },
        {
            'title': 'CBSE 12th Result 2024 Statistics Released - 88% Pass Percentage',
            'link': 'https://example.com/article9',
            'source': 'Indian Express',
            'search_query': 'results declared',
            'popularity_score': 11,
            'category': 'Results & Declarations',
            'important_dates': None
        },
        {
            'title': 'Mumbai University Final Year Results Declared on Official Portal',
            'link': 'https://example.com/article10',
            'source': 'Mid-Day',
            'search_query': 'Mumbai University',
            'popularity_score': 8,
            'category': 'Results & Declarations',
            'important_dates': None
        },

        # Placements & Rankings
        {
            'title': 'IIT Bombay Records Highest Package of Rs 3.6 Crore in Placement Season 2024',
            'link': 'https://example.com/article11',
            'source': 'Financial Express',
            'search_query': 'college placements',
            'popularity_score': 19,
            'category': 'Placements & Rankings',
            'important_dates': None
        },
        {
            'title': 'NIRF Rankings 2024: IISc Bangalore Tops Overall, Check Complete List',
            'link': 'https://example.com/article12',
            'source': 'The Wire',
            'search_query': 'NIRF rankings',
            'popularity_score': 15,
            'category': 'Placements & Rankings',
            'important_dates': None
        },
        {
            'title': 'Top Engineering Colleges Witness 100% Placement - Companies Offer Average 12 LPA',
            'link': 'https://example.com/article13',
            'source': 'Careers360',
            'search_query': 'engineering placements',
            'popularity_score': 13,
            'category': 'Placements & Rankings',
            'important_dates': None
        },
        {
            'title': 'NIT Trichy Placement 2024: 280 Companies Participate, Average Package Rs 15 LPA',
            'link': 'https://example.com/article14',
            'source': 'Shiksha.com',
            'search_query': 'campus recruitment',
            'popularity_score': 10,
            'category': 'Placements & Rankings',
            'important_dates': None
        },
        {
            'title': 'Best Medical Colleges in India 2024: AIIMS Delhi Ranks First',
            'link': 'https://example.com/article15',
            'source': 'Education Times',
            'search_query': 'best medical colleges',
            'popularity_score': 7,
            'category': 'Placements & Rankings',
            'important_dates': None
        },

        # Fees & Scholarships
        {
            'title': 'Government Announces New Scholarship Scheme Worth Rs 5000 Crore for SC/ST Students',
            'link': 'https://example.com/article16',
            'source': 'The Telegraph',
            'search_query': 'scholarship announcement',
            'popularity_score': 22,
            'category': 'Fees & Scholarships',
            'important_dates': ['January 20, 2025']
        },
        {
            'title': 'IIT Fee Hike Announced: BTech Fee Increased by 15% from Next Academic Year',
            'link': 'https://example.com/article17',
            'source': 'Business Today',
            'search_query': 'IIT fee increase',
            'popularity_score': 16,
            'category': 'Fees & Scholarships',
            'important_dates': None
        },
        {
            'title': 'NSP Scholarship 2024-25 Application Deadline Extended to December 25',
            'link': 'https://example.com/article18',
            'source': 'Jagran Josh',
            'search_query': 'NSP scholarship',
            'popularity_score': 14,
            'category': 'Fees & Scholarships',
            'important_dates': ['December 25, 2024']
        },
        {
            'title': 'AICTE Announces Financial Aid for Engineering Students - Apply Before Jan 15',
            'link': 'https://example.com/article19',
            'source': 'College Dunia',
            'search_query': 'AICTE scholarship',
            'popularity_score': 11,
            'category': 'Fees & Scholarships',
            'important_dates': ['January 15, 2025']
        },
        {
            'title': 'Education Loan Interest Rate Reduced by 2% - SBI Announces New Policy',
            'link': 'https://example.com/article20',
            'source': 'MoneyControl',
            'search_query': 'education loan',
            'popularity_score': 9,
            'category': 'Fees & Scholarships',
            'important_dates': None
        },

        # Policy & News
        {
            'title': 'NEP 2020 Implementation: UGC Releases New Guidelines for Universities',
            'link': 'https://example.com/article21',
            'source': 'University News',
            'search_query': 'NEP education policy',
            'popularity_score': 15,
            'category': 'Policy & News',
            'important_dates': None
        },
        {
            'title': 'Ministry of Education Launches New Online Learning Platform for Rural Students',
            'link': 'https://example.com/article22',
            'source': 'Press Information Bureau',
            'search_query': 'education ministry',
            'popularity_score': 12,
            'category': 'Policy & News',
            'important_dates': None
        },
        {
            'title': 'UGC Circular: New Norms for College Affiliation and Autonomy Status',
            'link': 'https://example.com/article23',
            'source': 'University World News',
            'search_query': 'UGC circular',
            'popularity_score': 10,
            'category': 'Policy & News',
            'important_dates': None
        },
        {
            'title': 'AICTE Revises Curriculum Guidelines for AI and Data Science Programs',
            'link': 'https://example.com/article24',
            'source': 'EdTech Review',
            'search_query': 'AICTE',
            'popularity_score': 8,
            'category': 'Policy & News',
            'important_dates': None
        },
        {
            'title': 'New Regulations Announced for Online Degree Programs in India',
            'link': 'https://example.com/article25',
            'source': 'Higher Education Digest',
            'search_query': 'regulations',
            'popularity_score': 7,
            'category': 'Policy & News',
            'important_dates': None
        },
    ]

    # Extended articles (3 per category for testing)
    extended_articles = [
        # Admissions & Exams
        {
            'title': 'CLAT 2025 Application Form Released - Check Eligibility Details',
            'link': 'https://example.com/extended1',
            'source': 'Law School News',
            'search_query': 'CLAT exam',
            'popularity_score': 6,
            'category': 'Admissions & Exams',
            'important_dates': None
        },
        {
            'title': 'Bangalore University Opens Admissions for PG Courses',
            'link': 'https://example.com/extended2',
            'source': 'Deccan Herald',
            'search_query': 'Bangalore University',
            'popularity_score': 5,
            'category': 'Admissions & Exams',
            'important_dates': None
        },
        {
            'title': 'Common Entrance Test Schedule for MBA Programs Announced',
            'link': 'https://example.com/extended3',
            'source': 'MBA Universe',
            'search_query': 'entrance exam',
            'popularity_score': 4,
            'category': 'Admissions & Exams',
            'important_dates': None
        },

        # Results & Declarations
        {
            'title': 'State Board Exam Results 2024: Karnataka SSLC Results Declared',
            'link': 'https://example.com/extended4',
            'source': 'Times Now',
            'search_query': 'results declared',
            'popularity_score': 6,
            'category': 'Results & Declarations',
            'important_dates': None
        },
        {
            'title': 'IGNOU Term End Exam Results Available on Official Website',
            'link': 'https://example.com/extended5',
            'source': 'Distance Education News',
            'search_query': 'results out',
            'popularity_score': 5,
            'category': 'Results & Declarations',
            'important_dates': None
        },
        {
            'title': 'National Talent Search Examination Results Announced',
            'link': 'https://example.com/extended6',
            'source': 'NCERT News',
            'search_query': 'announced',
            'popularity_score': 4,
            'category': 'Results & Declarations',
            'important_dates': None
        },

        # Placements & Rankings
        {
            'title': 'BITS Pilani Placement Report: Tech Giants Recruit 500+ Students',
            'link': 'https://example.com/extended7',
            'source': 'Campus Times',
            'search_query': 'placement drive',
            'popularity_score': 6,
            'category': 'Placements & Rankings',
            'important_dates': None
        },
        {
            'title': 'Top 10 MBA Colleges in India Based on ROI and Placement Records',
            'link': 'https://example.com/extended8',
            'source': 'MBA Insider',
            'search_query': 'ranking',
            'popularity_score': 5,
            'category': 'Placements & Rankings',
            'important_dates': None
        },
        {
            'title': 'Engineering Colleges with Best International Placements in 2024',
            'link': 'https://example.com/extended9',
            'source': 'Study Abroad Guide',
            'search_query': 'best',
            'popularity_score': 4,
            'category': 'Placements & Rankings',
            'important_dates': None
        },

        # Fees & Scholarships
        {
            'title': 'Maharashtra Scholarship Portal Opens for 2024-25 Applications',
            'link': 'https://example.com/extended10',
            'source': 'Maharashtra Times',
            'search_query': 'Maharashtra scholarship',
            'popularity_score': 6,
            'category': 'Fees & Scholarships',
            'important_dates': ['December 30, 2024']
        },
        {
            'title': 'Private University Fee Structure Comparison 2024-25',
            'link': 'https://example.com/extended11',
            'source': 'Education Today',
            'search_query': 'private university fees',
            'popularity_score': 5,
            'category': 'Fees & Scholarships',
            'important_dates': None
        },
        {
            'title': 'Study Abroad Scholarships: Chevening Awards 2025 Applications Open',
            'link': 'https://example.com/extended12',
            'source': 'International Education',
            'search_query': 'Chevening scholarship',
            'popularity_score': 4,
            'category': 'Fees & Scholarships',
            'important_dates': ['January 31, 2025']
        },

        # Policy & News
        {
            'title': 'Government Plans to Open 100 New Skill Development Centers',
            'link': 'https://example.com/extended13',
            'source': 'Skill India News',
            'search_query': 'government',
            'popularity_score': 6,
            'category': 'Policy & News',
            'important_dates': None
        },
        {
            'title': 'New Framework for Teacher Training Programs Announced',
            'link': 'https://example.com/extended14',
            'source': 'Education World',
            'search_query': 'announcement',
            'popularity_score': 5,
            'category': 'Policy & News',
            'important_dates': None
        },
        {
            'title': 'Digital University Initiative Launched to Boost Online Education',
            'link': 'https://example.com/extended15',
            'source': 'EdTech Times',
            'search_query': 'update',
            'popularity_score': 4,
            'category': 'Policy & News',
            'important_dates': None
        },
    ]

    return {'top': top_articles, 'extended': extended_articles}


if __name__ == '__main__':
    print("\n" + "="*70)
    print("📧 NEWZINATOR UI TEST - Sending Test Email")
    print("="*70)

    # Validate environment variables
    if not CONFIG['sender_email'] or not CONFIG['sender_password']:
        print("❌ Error: SENDER_EMAIL and SENDER_PASSWORD must be set in .env file")
        exit(1)

    if not CONFIG['recipient_emails'] or CONFIG['recipient_emails'] == ['']:
        print("❌ Error: RECIPIENT_EMAILS must be set in .env file")
        exit(1)

    print(f"\n✓ Configuration loaded successfully")
    print(f"✓ Sender: {CONFIG['sender_email']}")
    print(f"✓ Recipients: {', '.join(CONFIG['recipient_emails'])}")

    # Create mock articles
    print(f"\n📝 Creating mock articles for testing...")
    articles_data = create_mock_articles()
    print(f"✓ Created {len(articles_data['top'])} top articles")
    print(f"✓ Created {len(articles_data['extended'])} extended articles")

    # Create email sender and send test email
    print(f"\n📤 Sending test email...")
    sender = EmailSender(
        CONFIG['sender_email'],
        CONFIG['sender_password'],
        CONFIG['smtp_server'],
        CONFIG['smtp_port']
    )

    success = sender.send_email(CONFIG['recipient_emails'], articles_data)

    if success:
        print("\n" + "="*70)
        print("✅ TEST COMPLETE - Check your email to review the new layout!")
        print("="*70)
    else:
        print("\n❌ Test failed - please check the error messages above")
