# Huong Dan Chay Tool LiveLead Radar

Tai lieu nay dung cho cac ban muon tu tim livestream/webinar/su kien online co khach hang tiem nang, sau do lay goi y tuong tac de comment, follow-up va tao lead.

## 1. Chuan Bi

Can cai san:

- Python 3.10 tro len
- Source code project `LiveLead Radar`
- File `.env` co API key neu muon tim live that bang API

Neu chua co moi truong ao, chay trong PowerShell tai thu muc project:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Cau Hinh API Key

Copy file mau:

```powershell
copy .env.example .env
```

Mo file `.env` va dien key neu co:

```text
YOUTUBE_API_KEY=your_youtube_api_key
SERPAPI_API_KEY=your_serpapi_api_key
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.0-flash-lite
```

Ghi chu:

- `YOUTUBE_API_KEY`: dung de tim livestream tren YouTube.
- `SERPAPI_API_KEY`: dung de tim Google Events/Google Search.
- `GEMINI_API_KEY`: dung de AI phan tich lead va goi y cach tuong tac.
- Neu thieu API key, tool van chay bang mock/manual mode.
- Khong upload file `.env` len GitHub.

## 3. Chay Tool

Trong PowerShell tai thu muc project:

```powershell
.venv\Scripts\activate
streamlit run app.py
```

Mo trinh duyet tai:

```text
http://127.0.0.1:8501
```

## 4. Cach Tim Livestream

Trong sidebar, dien cac truong:

- `Industry`: chon linh vuc, vi du `Headhunt`, `Marketing`, `Fintech`, hoac `Any / No limit`.
- `Keyword`: nhap tu khoa tim kiem.
- `Region`: vi du `Global`, `Asia`, `Singapore`, `Vietnam`, `United States`.
- `Platform`: chon nguon tim:
  - `YouTube`
  - `SerpAPI/Google Events`
  - `Manual LinkedIn URL`
  - `Manual Entry`
- `Number of results`: so ket qua muon lay.

Nen bat cac filter:

- `Only events today/live or upcoming`: chi lay live dang dien ra hom nay hoac sap dien ra.
- `Require high view/audience signal`: loai livestream it view/yeu audience.
- `Minimum YouTube viewers/views`: nguong view/viewer toi thieu, mac dinh 500.

Neu dung Gemini:

- Bat `Use Gemini AI analysis`.
- De `Gemini-analyzed top results` la 1 hoac 2 neu dang dung free tier.

Sau do bam:

```text
Search
```

## 5. Goi Y Keyword De Tim

Headhunt / HR:

```text
AI headhunt livestream
recruiting webinar talent acquisition live
AI recruiting summit 2026
talent acquisition livestream HR leaders
recruitment agency growth webinar
```

Marketing:

```text
marketing livestream lead generation
AI marketing webinar 2026
growth marketing summit livestream
creator commerce live brands
digital marketing conference live
```

Fintech / Payments:

```text
fintech payments livestream
cross border payments webinar
embedded finance summit live
digital payments conference 2026
```

Tokenization / RWA:

```text
RWA tokenization summit live
stablecoin webinar institutional adoption
digital assets conference livestream
real world assets tokenization 2026
```

Neu khong biet tim nganh nao, chon `Any / No limit` va nhap keyword mo rong nhu:

```text
AI business livestream 2026
founder webinar live
B2B sales livestream
industry summit livestream
```

## 6. Cach Doc Ket Qua

Sau khi search, tool hien 3 tab:

- `Ranked Results`: danh sach livestream da cham diem.
- `Suggested Interactions`: comment, DM, next action va phan tich GenAI neu co.
- `Full Data`: tat ca cot du lieu day du.

Can uu tien cac cot:

- `lead_score`: diem lead tu 0-100.
- `priority`:
  - A: nen uu tien cao
  - B: co tiem nang
  - C: theo doi them
  - D: uu tien thap
- `estimated_scale`, `current_viewers`, `view_count`, `audience_signal`: xem livestream co du lon khong.
- `target_audience`: doi tuong co kha nang tham gia.
- `genai_customer_presence`: AI nhan dinh co khach hang tiem nang nao.
- `genai_sales_reasoning`: ly do co the tao lead.
- `pre_event_comment`, `live_event_comment`, `post_event_comment`, `follow_up_dm`: noi dung tuong tac.
- `next_action`: hanh dong tiep theo nen lam.

## 7. Cach Tuong Tac Voi Livestream

### Neu livestream sap dien ra

- Comment truoc su kien bang 1 cau hoi co gia tri.
- Follow organizer/speaker.
- Luu link su kien va lich live.
- Chuan bi 1-2 cau hoi live chat.
- Sau khi co nguoi tuong tac voi comment, moi follow-up DM.

### Neu livestream dang dien ra

- Vao som de doc context.
- Comment 1 cau hoi cu the, khong ban hang truc tiep.
- Ghi lai ten speaker, organizer, nguoi comment tich cuc.
- Neu ai do phan hoi hoac hoi them, luu thanh lead.
- Sau live, gui DM ngan gon dua tren noi dung da trao doi.

### Neu livestream da dien ra

- Xem replay/recap.
- Comment mot insight hoac takeaway cu the.
- Tim speaker, organizer, sponsor, nguoi comment noi bat.
- Follow-up bang loi mo dau co context, khong copy-paste spam.

## 8. Cach Hoi Gemini

Sau khi co ket qua, mo phan:

```text
Ask Gemini about livestream lead strategy
```

Vi du cau hoi:

```text
Trong cac livestream nay, livestream nao vua co nhieu view vua co nhieu khach hang tiem nang trong linh vuc Headhunt?
```

Hoac:

```text
Toi nen tuong tac voi cac livestream nay nhu the nao de tao lead nhung khong spam?
```

Neu Gemini bi loi:

- `429 TooManyRequests`: da vuot rate limit/quota. Giam `Gemini-analyzed top results` xuong 1-2 hoac cho vai phut.
- `503 ServiceUnavailable`: Gemini dang qua tai. Thu lai sau.
- Neu can chay nhanh, tat `Use Gemini AI analysis`, tool van co rule-based suggestions.

## 9. Export Excel

Sau khi co ket qua, bam:

```text
Export to Excel
```

File se nam trong:

```text
data/output/
```

Workbook chinh chi gom 1 sheet:

- `Livestream Database`: database day du de loc, gui team, va theo doi lead.

Neu can form da nen tang, mo phan:

```text
Crawl livestreams to your multi-platform template Excel
```

Bam:

```text
Crawl and export template Excel
```

File template gom cac cot nhu LinkedIn, Facebook, Twitter/X, Instagram, TikTok, YouTube, Pinterest, Threads, Forum, Discord, Website, Email va cot tuong tac tuong ung.

## 10. Quy Tac An Toan

- Khong auto scrape LinkedIn.
- LinkedIn chi dung manual input: paste URL vao tool.
- Khong spam comment/DM.
- Khong noi minh da tham gia su kien neu chua tham gia.
- Khong gui pitch ban hang dai ngay comment dau tien.
- Uu tien comment co insight/cau hoi that, sau do moi follow-up.

## 11. Workflow De Lam Hang Ngay

1. Chon industry hoac `Any / No limit`.
2. Nhap keyword theo nganh.
3. Bat filter live/upcoming va high audience.
4. Search.
5. Doc `lead_score`, `priority`, `audience_signal`.
6. Mo `Suggested Interactions`.
7. Chon livestream Priority A/B.
8. Vao link livestream/su kien.
9. Comment theo goi y, sua lai cho tu nhien.
10. Luu nguoi tuong tac vao CRM/Excel.
11. Follow-up DM neu co tin hieu quan tam.
12. Export Excel de bao cao.
