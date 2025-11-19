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

# Category definitions
ARTICLE_CATEGORIES = {
    'Admissions & Exams': [],
    'Results & Declarations': [],
    'Placements & Rankings': [],
    'Fees & Scholarships': [],
    'Policy & News': []
}


class EmailSender:
    """Handles email sending with Liquid Glass design"""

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
        Create HTML for a category section with Liquid Glass design
        """
        # Glass-inspired color palette with subtle tints
        category_colors = {
            'Admissions & Exams': {
                'gradient': 'linear-gradient(135deg, rgba(59, 130, 246, 0.08) 0%, rgba(99, 102, 241, 0.08) 100%)',
                'border': 'rgba(59, 130, 246, 0.2)',
                'accent': '#3b82f6',
                'bg': 'rgba(59, 130, 246, 0.05)',
                'text': '#1e40af'
            },
            'Results & Declarations': {
                'gradient': 'linear-gradient(135deg, rgba(251, 146, 60, 0.08) 0%, rgba(249, 115, 22, 0.08) 100%)',
                'border': 'rgba(251, 146, 60, 0.2)',
                'accent': '#f97316',
                'bg': 'rgba(251, 146, 60, 0.05)',
                'text': '#c2410c'
            },
            'Placements & Rankings': {
                'gradient': 'linear-gradient(135deg, rgba(168, 85, 247, 0.08) 0%, rgba(147, 51, 234, 0.08) 100%)',
                'border': 'rgba(168, 85, 247, 0.2)',
                'accent': '#a855f7',
                'bg': 'rgba(168, 85, 247, 0.05)',
                'text': '#7e22ce'
            },
            'Fees & Scholarships': {
                'gradient': 'linear-gradient(135deg, rgba(34, 197, 94, 0.08) 0%, rgba(22, 163, 74, 0.08) 100%)',
                'border': 'rgba(34, 197, 94, 0.2)',
                'accent': '#22c55e',
                'bg': 'rgba(34, 197, 94, 0.05)',
                'text': '#15803d'
            },
            'Policy & News': {
                'gradient': 'linear-gradient(135deg, rgba(236, 72, 153, 0.08) 0%, rgba(219, 39, 119, 0.08) 100%)',
                'border': 'rgba(236, 72, 153, 0.2)',
                'accent': '#ec4899',
                'bg': 'rgba(236, 72, 153, 0.05)',
                'text': '#be185d'
            },
        }

        colors = category_colors.get(category_name, {
            'gradient': 'linear-gradient(135deg, rgba(148, 163, 184, 0.08) 0%, rgba(100, 116, 139, 0.08) 100%)',
            'border': 'rgba(148, 163, 184, 0.2)',
            'accent': '#64748b',
            'bg': 'rgba(148, 163, 184, 0.05)',
            'text': '#475569'
        })

        count_display = f" ({len(articles)})" if show_count else ""

        html = f"""
        <div style="margin-bottom: 24px;">
            <div style="background: {colors['gradient']}; border: 1px solid {colors['border']}; backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); padding: 12px 18px; border-radius: 12px; margin-bottom: 2px;">
                <h2 style="margin: 0; font-size: 11px; font-weight: 600; color: {colors['text']}; text-transform: uppercase; letter-spacing: 0.8px;">
                    {category_name}{count_display}
                </h2>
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
                importance_color = "#ef4444"
                glow = "0 0 8px rgba(239, 68, 68, 0.2)"
            elif score >= 8:
                importance = "★★"
                importance_color = "#f59e0b"
                glow = "0 0 8px rgba(245, 158, 11, 0.2)"
            else:
                importance = "★"
                importance_color = "#3b82f6"
                glow = "0 0 8px rgba(59, 130, 246, 0.2)"

            if len(title) > 120:
                title = title[:117] + '...'

            source = article.get('source', 'Unknown Source')
            if len(source) > 30:
                source = source[:27] + '...'

            date_info = ""
            if important_dates:
                date_info = f'<div style="margin: 6px 0 0 0; color: #ef4444; font-size: 10px; font-weight: 600; display: inline-flex; align-items: center; background: rgba(239, 68, 68, 0.08); padding: 3px 8px; border-radius: 6px; border: 1px solid rgba(239, 68, 68, 0.15);">📅 {", ".join(important_dates[:2])}</div>'

            html += f"""
            <div style="padding: 16px 18px;
            background: rgba(255, 255, 255, 0.6);
            border: 1px solid rgba(255, 255, 255, 0.3);
            border-radius: 12px;
            margin-bottom: 8px;
            box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05), {glow};">
                <table width="100%" cellpadding="0" cellspacing="0" border="0">
                    <tr>
                        <td width="28" style="vertical-align: middle; padding: 0;">
                            <span style="display: block;
                            text-align: center;
                            line-height: 28px;
                            background: {colors['gradient']};
                            color: {colors['text']};
                            width: 28px;
                            height: 28px;
                            border-radius: 8px;
                            font-weight: 700;
                            font-size: 11px;
                            border: 1px solid {colors['border']};">{idx}</span>
                        </td>
                        <td style="vertical-align: middle; padding: 0 12px;">
                            <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 6px;">
                                <span style="background: rgba(255, 255, 255, 0.8); color: {importance_color}; padding: 2px 8px; border-radius: 6px; font-size: 9px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.3px; white-space: nowrap; border: 1px solid rgba(0, 0, 0, 0.06);">{importance}</span>
                                <span style="background: rgba(59, 130, 246, 0.08); color: #1e40af; padding: 2px 8px; border-radius: 6px; font-size: 8px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.2px; white-space: nowrap; border: 1px solid rgba(59, 130, 246, 0.15);">📰 {source}</span>
                                <span style="background: rgba(0, 0, 0, 0.03); color: #64748b; padding: 2px 8px; border-radius: 6px; font-size: 8px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.2px; border: 1px solid rgba(0, 0, 0, 0.06);">{query[:25]}</span>
                            </div>

                            <h3 style="margin: 4px 0; color: #1e293b; font-size: 13px; line-height: 1.5; font-weight: 600;">{title}</h3>
                            {date_info}
                        </td>
                        <td width="60" style="vertical-align: middle; padding: 0; text-align: right;">
                            <a href="{link}" target="_blank" style="display: inline-block; height: 24px; line-height: 24px; padding: 0 12px; background: {colors['gradient']}; color: {colors['text']}; text-decoration: none; border-radius: 8px; font-weight: 600; font-size: 9px; text-transform: uppercase; letter-spacing: 0.3px; white-space: nowrap; border: 1px solid {colors['border']}; box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05); text-align: center;">Read →</a>
                        </td>
                    </tr>
                </table>
            </div>
            """

        html += """</div>"""
        return html

    def create_email_body(self, articles_data):
        """Create HTML email body with Liquid Glass design"""
        current_time = datetime.now()

        top_articles = articles_data.get('top', [])
        extended_articles = articles_data.get('extended', [])

        top_categories = self.organize_by_category(top_articles)
        extended_categories = self.organize_by_category(extended_articles)

        html = f"""
        <html>
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
            </head>
            <body style="font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; line-height: 1.6; color: #1e293b; background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 50%, #fce7f3 100%); padding: 20px; margin: 0;">
                <div style="max-width: 750px; margin: 0 auto; background: rgba(255, 255, 255, 0.7); border-radius: 24px; overflow: hidden; box-shadow: 0 20px 60px rgba(0, 0, 0, 0.08), 0 0 1px rgba(0, 0, 0, 0.1); backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px); border: 1px solid rgba(255, 255, 255, 0.5);">

                    <!-- Header with Liquid Glass Effect -->
                    <div style="background: linear-gradient(135deg, rgba(59, 130, 246, 0.1) 0%, rgba(147, 51, 234, 0.1) 100%); padding: 32px 28px; display: flex; align-items: center; border-bottom: 1px solid rgba(255, 255, 255, 0.3);">
                        <div style="flex: 1;">
                            <h1 style="margin: 0; font-size: 24px; font-weight: 700; letter-spacing: -0.5px; background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text;">📰 Daily News Digest</h1>
                            <p style="margin: 4px 0 0 0; font-size: 11px; color: #64748b; font-weight: 500;">Curated news for education enthusiasts</p>
                        </div>
                        <div style="text-align: right;">
                            <div style="background: rgba(255, 255, 255, 0.8); padding: 8px 14px; border-radius: 12px; border: 1px solid rgba(0, 0, 0, 0.06); box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);">
                                <p style="margin: 0; font-size: 10px; color: #3b82f6; font-weight: 700; text-transform: uppercase; letter-spacing: 0.5px;">{current_time.strftime('%B %d, %Y')}</p>
                            </div>
                        </div>
                    </div>

                    <!-- Content -->
                    <div style="padding: 28px 24px;">
        """

        category_order = list(ARTICLE_CATEGORIES.keys()) + ['Miscellaneous']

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
                    <div style="padding: 28px 24px; border-top: 1px solid rgba(255, 255, 255, 0.3); background: linear-gradient(180deg, rgba(255, 255, 255, 0.3) 0%, rgba(255, 255, 255, 0.5) 100%);">
                        <div style="background: linear-gradient(135deg, rgba(236, 72, 153, 0.1) 0%, rgba(239, 68, 68, 0.1) 100%); padding: 16px 20px; border-radius: 16px; margin-bottom: 24px; text-align: center; border: 1px solid rgba(236, 72, 153, 0.2); box-shadow: 0 4px 12px rgba(236, 72, 153, 0.08);">
                            <h2 style="margin: 0; font-size: 14px; font-weight: 700; background: linear-gradient(135deg, #ec4899 0%, #ef4444 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; letter-spacing: 0.3px;">📰 MORE ESSENTIAL NEWS</h2>
                            <p style="margin: 4px 0 0 0; font-size: 10px; color: #be185d; font-weight: 500;">Additional important articles by category</p>
                        </div>
            """

            for cat in category_order:
                if cat in extended_categories and extended_categories[cat]:
                    html += self.create_category_section(cat, extended_categories[cat], show_count=True)

            html += """
                    </div>
            """

        html += """
                    <!-- Footer with Glass Effect -->
                    <div style="background: rgba(255, 255, 255, 0.5); padding: 20px 28px; text-align: center; border-top: 1px solid rgba(255, 255, 255, 0.3);">
                        <p style="font-size: 10px; color: #64748b; margin: 0; font-weight: 500;">
                            Daily education & college news • Curated with ❤️
                        </p>
                        <p style="font-size: 9px; color: #94a3b8; margin: 6px 0 0 0;">
                            Inspired by Apple's Liquid Glass Design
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
                msg['Subject'] = f'📰 Daily News [Glass Design] - {datetime.now().strftime("%b %d, %Y")}'
                msg['From'] = self.sender_email
                msg['To'] = recipient

                html = self.create_email_body(articles_data)
                msg.attach(MIMEText(html, 'html'))

                server.send_message(msg)
                print(f"✓ Glass design test email sent to {recipient}")

            server.quit()
            print("✓ All glass design emails sent successfully!")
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
    print("✨ NEWZINATOR LIQUID GLASS DESIGN TEST - Inspired by Apple")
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
    print(f"\n📝 Creating mock articles for Glass design testing...")
    articles_data = create_mock_articles()
    print(f"✓ Created {len(articles_data['top'])} top articles")
    print(f"✓ Created {len(articles_data['extended'])} extended articles")

    # Create email sender and send test email
    print(f"\n📤 Sending Liquid Glass design test email...")
    sender = EmailSender(
        CONFIG['sender_email'],
        CONFIG['sender_password'],
        CONFIG['smtp_server'],
        CONFIG['smtp_port']
    )

    success = sender.send_email(CONFIG['recipient_emails'], articles_data)

    if success:
        print("\n" + "="*70)
        print("✅ LIQUID GLASS TEST COMPLETE - Check your email!")
        print("="*70)
        print("\nGlass Design Features:")
        print("  ✨ Translucent backgrounds with subtle gradients")
        print("  ✨ Soft shadows and depth effects")
        print("  ✨ Rounded corners (12px-24px radius)")
        print("  ✨ Light, airy color palette")
        print("  ✨ Refined typography with gradient headers")
        print("  ✨ Subtle borders with transparency")
        print("  ✨ Clean, modern Apple-inspired aesthetic")
        print("="*70)
    else:
        print("\n❌ Test failed - please check the error messages above")
