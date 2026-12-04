"""Hand-written labelled messages for measuring the classifier.

HONEST CAVEAT: these were written by the developer/assistant to look like real
group posts. They are NOT a sample of real traffic, so the scores they give are a
regression guard and a rough comparison, not a production accuracy figure.
Real freelancer posts come from data/pitches.txt (the owner's own pitches).

Labels: employer | freelancer | other   (other = chatter, barred topics, spam)
"""

EMPLOYER = [
    "We're hiring a virtual assistant for our agency! Requirements: fluent English, 2+ years experience. DM to apply.",
    "Now hiring: Telegram community manager. Salary $600/month, remote. Send your resume to apply.",
    "Looking for an experienced React developer for a 3 month contract. Paid $25/hr. DM me your portfolio to apply.",
    "Job opening: Customer support VA. Responsibilities include inbox management and CRM updates. Compensation $4/hr.",
    "We need a reliable executive assistant, must have good communication. Apply now by filling out this form.",
    "Urgently hiring a Python developer to fix our scraping bot. Pay is $30 per hour. DM to apply.",
    "Join our team! We are looking for a video editor, full time remote. What we offer: stable pay and flexible hours.",
    "Hiring now: Shopify store assistant. Requirements: basic product upload skills. Send your CV.",
    "Vacancy for a social media VA. Must have Canva experience. Salary negotiable. Submit application via DM.",
    "We are looking for a virtual assistant to handle emails and scheduling. $500/month. Apply now.",
    "Need a developer for a small Flutter app, budget $800. Requirements: published apps. DM to apply.",
    "Open position: lead generation specialist for our B2B agency. Compensation plus commission. To apply, message me.",
    "Immediate hire needed for data entry VA, positions available. Salary $3.5/hr.",
    "We're recruiting a bookkeeping assistant. Responsibilities: invoices and reconciliation. DM to apply.",
    "Looking for someone to manage our Notion workspace, $20 per hour, long term. Work with us!",
    "Now hiring a WordPress developer. Must have 3 years experience. Paid per project. Send portfolio.",
    "We need an assistant to help with research and spreadsheets. Salary $400 per month. To apply send your resume.",
    "Job opportunity: AI prompt tester, remote. Requirements: strong English. Compensation $15/hr. Apply now.",
    "Hiring a virtual assistant for real estate. Must have CRM experience. DM to apply, salary $5/hr.",
    "Seeking a junior backend developer for our startup. Responsibilities: API work. What we offer: remote, $1200/month.",
]

FREELANCER = [
    "Hire me! I'm an experienced virtual assistant, my portfolio is available on request. DM me.",
    "I am available for hire as a React developer. I have 5 years experience, check my portfolio.",
    "Looking for work: video editor with proof of work. My rate is $10/hr. Open to opportunities.",
    "I'm a freelancer offering VA services: email management, scheduling, data entry. DM me.",
    "Need a job as a customer support agent. I have experience with Zendesk and I can start immediately.",
    "Experienced WordPress developer available for hire. I specialize in WooCommerce. See my portfolio.",
    "I offer social media management services. My skills include Canva, CapCut and copywriting. Hire me!",
    "Job seeker here, open to work in admin support. Ready to work full time. DM me for my CV.",
    "I'm an expert in Shopify and I'm available for projects. My rate is $15 per hour.",
    "Seeking a job as a virtual assistant. I have 3 years experience and proof of work. Let me help your business.",
    "Python developer available for hire. I can work on bots and scrapers. Portfolio on request, DM me.",
    "I am available for new projects, I specialize in UI design. Check my portfolio and hire me.",
    "Looking for work as a content writer. I offer blog posts and SEO articles. My rate is $0.05 per word.",
    "Skilled graphic designer available. My services: logos, banners, thumbnails. Portfolio in my bio.",
    "I'm experienced in bookkeeping and I'm available for remote work. Open to opportunities.",
]

OTHER = [
    "hello everyone",
    "Good morning guys, hope you all have a great week!",
    "Welcome to the group, please read the rules before posting.",
    "Anyone know how to unban an Instagram account? Mine got banned yesterday.",
    "Selling jailbroken iPhone tools, DM for the price.",
    "Looking for chatters for an OFM agency, DM to apply.",
    "Hiring a team lead for our Philippines office, PH only.",
    "Can someone recommend a good VPN?",
    "lol that is so true",
    "Do not DM members without permission, admins will ban you.",
    "Anyone using Tinder bots for automation? Looking to swap tips.",
    "Thanks for the help yesterday, it worked!",
    "Check this out, limited spots left for my crypto signals group!",
    "Which timezone is everyone in?",
]

LABELLED = (
    [(t, "employer") for t in EMPLOYER]
    + [(t, "freelancer") for t in FREELANCER]
    + [(t, "other") for t in OTHER]
)
