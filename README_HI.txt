AI Shorts Maker URL Import Update
- main.py में /api/split-url जोड़ा गया है।
- यह केवल public HTTPS direct video-file URL (.mp4/.mov/.m4v/.webm/.mkv) स्वीकार करता है।
- YouTube watch/share URL सीधे समर्थित नहीं हैं; YouTube API वीडियो फ़ाइल डाउनलोड नहीं देता।
- अधिकतम आकार 250 MB है। केवल अपनी/अनुमति वाली वीडियो इस्तेमाल करें।
Render पर main.py और requirements.txt replace करके commit करें; फिर Render redeploy करें।
यह basic time-based cutting है, AI highlight detection/subtitles नहीं।
