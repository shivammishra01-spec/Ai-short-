AI Shorts Maker - Render Backend (Starter)

यह backend वीडियो Upload लेकर FFmpeg से चुनी गई अवधि के clips बनाता है
और ZIP फाइल के रूप में लौटाता है। यह अभी AI highlight detection नहीं करता।

GitHub पर upload:
1. GitHub में नया repository बनाएं: ai-shorts-render-backend
2. इस ZIP को extract करके सभी files repository के root में upload करें।
3. Render Dashboard -> New -> Web Service -> GitHub repository चुनें।
4. Runtime/Language: Docker चुनें।
5. Plan: Free (केवल testing) चुनें।
6. Create Web Service / Deploy करें।
7. Deploy पूरा होने पर https://YOUR-SERVICE.onrender.com/ खोलें।
   JSON में status: ok दिखना चाहिए।
8. API test करने के लिए https://YOUR-SERVICE.onrender.com/docs खोलें।

API:
POST /api/split
multipart form:
- video: MP4/MOV/WEBM/MKV file
- duration: 30, 45, or 60
- count: 1, 2, 3, or 5

Response: ZIP containing MP4 clips.

सुरक्षा/सीमाएँ:
- शुरुआती demo में CORS "*" खुला है; public launch से पहले अपनी website domain तक सीमित करें।
- Render Free filesystem स्थायी नहीं है। यह API हर request पर temporary files बनाती है और ZIP लौटाती है।
- बहुत बड़ी वीडियो फाइल या लंबे वीडियो Free instance की memory/time सीमा पार कर सकते हैं।
- केवल अपनी या उपयोग की अनुमति वाली वीडियो प्रोसेस करें।
- YouTube URL downloader इसमें शामिल नहीं है।
- Automatic AI highlight detection, subtitles, vertical reframing अभी शामिल नहीं हैं।
