# وكيل أخبار النجم الساحلي (خاص بك، مجاني)

وكيل ذكي مستقل يخدم من حساباتك أنت:
1. يبحث في Google News على أخبار النجم الساحلي.
2. يفرزها ويرتبها مع Gemini (يتفادى المكرر، يترجم، يكتب بأسلوب موقعك، يذكر المصدر).
3. ينشر في Blogger.
4. ينشر الرابط والنص في صفحة الفيسبوك.

يعمل كل 6 سوايع على GitHub Actions (مجاني، حتى وكومبيوترك طافي).

## الملفات
- `agent.py` : كود الوكيل.
- `news.yml` : ملف التوقيت، حطو في المسار `.github/workflows/news.yml`.
- `posted.json` : ذاكرة الأخبار المنشورة (أنشئ ملف بهذا الاسم وحط فيه `{"posted": []}`).

## خطوة 1: GitHub (الاستضافة المجانية)
1. سجل حساب على github.com (مجاني).
2. اعمل مستودع (repository) جديد، سمّيه مثلا `news-agent`، وخلّيه Public (المجاني غير محدود للمستودعات العمومية، والمفاتيح تبقى مخفية في Secrets).
3. ارفع الملفات: `agent.py` في الجذر، `news.yml` في `.github/workflows/`.

## خطوة 2: مفتاح Gemini (العقل، مجاني)
1. ادخل على aistudio.google.com بحساب Google متاعك.
2. Get API key ثم Create API key وانسخه.
الطبقة المجانية تكفي برشا لهذا الاستعمال.

## خطوة 3: Blogger (النشر)
تحتاج Client ID + Secret + Refresh token من حساب Google اللي فيه المدونة:
1. console.cloud.google.com ثم مشروع جديد.
2. APIs & Services ثم Library ثم فعّل Blogger API v3.
3. OAuth consent screen: External، اسم التطبيق، إيميلك، وزيد إيميلك كـ Test user.
4. Credentials ثم Create OAuth client ID ثم نوع Desktop app. انسخ Client ID و Client Secret.
5. ادخل على developers.google.com/oauthplayground ثم علامة الترس (فوق يمين) ثم علّم Use your own OAuth credentials وحط الـ ID والـ Secret.
6. في القائمة اليسرى اكتب في الخانة: `https://www.googleapis.com/auth/blogger` ثم Authorize APIs وسجل دخول بحساب المدونة.
7. اضغط Exchange authorization code for tokens وانسخ Refresh token.

معرّف مدونتك forza-ess.net محطوط في الكود: `6152839707014702340`. إذا تقصد مدونة أخرى، بدّل قيمة `BLOGGER_BLOG_ID` في الـ Secrets.

## خطوة 4: فيسبوك (النشر على الصفحة)
1. developers.facebook.com ثم My Apps ثم Create App ثم اختار Other ثم Business.
2. من لوحة التطبيق افتح Graph API Explorer، اختار تطبيقك، وزيد الصلاحيات: `pages_manage_posts` و `pages_read_engagement` و `pages_show_list`، بعد Generate Access Token (سجل دخول بحساب فيسبوك متاعك واختار صفحتك).
3. الصق التوكن في Access Token Debugger (في نفس الموقع) واضغط Extend Access Token (يعطيك توكن طويل 60 يوم).
4. افتح هذا الرابط (بدّل PASTE بالتوكن الطويل):
   `https://graph.facebook.com/v21.0/me/accounts?access_token=PASTE`
   يعطيك قائمة صفحاتك: خذ `id` متاع الصفحة (هو FB_PAGE_ID) و `access_token` متاعها (هذا توكن صفحة ما يخلصش).
5. التطبيق يبقى في وضع Development، يكفي لأنك أنت مالك التطبيق والصفحة.

إذا ما تحبش تعمل خطوة فيسبوك توة: خلي FB_PAGE_ID و FB_PAGE_TOKEN فارغين، والوكيل ينشر في Blogger فقط ويطبع نص الفيسبوك في السجل باش تحطو إنت بيدك.

## خطوة 5: حط المفاتيح في GitHub
في المستودع: Settings ثم Secrets and variables ثم Actions ثم New repository secret لكل واحد:

| الاسم | منين تجيبو |
|---|---|
| `GEMINI_API_KEY` | خطوة 2 |
| `GOOGLE_CLIENT_ID` | خطوة 3.4 |
| `GOOGLE_CLIENT_SECRET` | خطوة 3.4 |
| `GOOGLE_REFRESH_TOKEN` | خطوة 3.7 |
| `FB_PAGE_ID` | خطوة 4.4 |
| `FB_PAGE_TOKEN` | خطوة 4.4 |
| `BLOGGER_BLOG_ID` | اختياري (المعرف محطوط للـ forza-ess.net) |

## خطوة 6: جرب
في المستودع: Actions ثم news-agent ثم Run workflow. شوف السجل: كان كل شيء باهي ينشر أول خبر. من بعد يخدم وحده كل 6 سوايع.

## ملاحظات
- الكل مجاني: GitHub Actions (مستودع عمومي)، Gemini الطبقة المجانية، Blogger، Graph API.
- توكن صفحة الفيسبوك من الخطوة 4.4 ما يخلصش. كان يوما فيسبوك يرفض، عاود الخطوة 4 برك.
- تنجم تبدل عدد الأخبار في كل دورة بمتغير `MAX_POSTS_PER_RUN` (المبدئي 2).
- للتجربة بدون نشر: عرّف متغير `DRY_RUN=1` في Environment variables، يطبع شنية بش ينشر برك.
