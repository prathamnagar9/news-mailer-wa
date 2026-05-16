import os
import feedparser
import re
from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse

app = Flask(__name__)

WORLD_NEWS_URL = "http://feeds.bbci.co.uk/news/world/rss.xml"
INDIA_NEWS_URL = "https://feeds.feedburner.com/ndtvnews-india-news"

def clean_html(raw_html):
    cleanr = re.compile('<.*?>')
    return re.sub(cleanr, '', raw_html).strip()

def get_top_news(feed_url, limit=5):
    feed = feedparser.parse(feed_url)
    news_text = ""
    for i, entry in enumerate(feed.entries[:limit], 1):
        title = entry.title
        link = entry.link.split('#')[0].split('?')[0]
        
        summary = entry.get('summary', '')
        summary = clean_html(summary)
        if len(summary) > 100:
            summary = summary[:97] + "..."
            
        news_text += f"*{i}. {title}*\n"
        if summary:
            news_text += f"_{summary}_\n"
        news_text += f"🔗 {link}\n\n"
        
    return news_text

def chunk_text(text, max_len=1500):
    """Splits long text into smaller chunks to bypass Twilio's character limit."""
    chunks = []
    paragraphs = text.split('\n\n')
    current_chunk = ""
    
    for p in paragraphs:
        if len(current_chunk) + len(p) + 2 < max_len:
            current_chunk += p + "\n\n"
        else:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = p + "\n\n"
            
    if current_chunk:
        chunks.append(current_chunk.strip())
        
    return chunks

@app.route("/webhook", methods=['POST'])
def webhook():
    incoming_msg = request.values.get('Body', '').lower().strip()
    resp = MessagingResponse()

    if 'news' in incoming_msg or incoming_msg in ['hi', 'hello']:
        world_news = get_top_news(WORLD_NEWS_URL, 5)
        india_news = get_top_news(INDIA_NEWS_URL, 5)
        
        full_reply = f"🗞️ *LIVE ON-DEMAND NEWS*\n\n" \
                     f"🗺️ *WORLD NEWS*\n{world_news}" \
                     f"🇮🇳 *INDIA NEWS*\n{india_news}"
                     
        message_chunks = chunk_text(full_reply)
        for chunk in message_chunks:
            resp.message(chunk)
            
    else:
        resp.message("Hello! Send the word *news* to get the latest headlines right now.")
        
    return str(resp)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
