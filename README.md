# TikTok Shop API Integration MVP

FastAPI application dengan integrasi lengkap TikTok Shop, autentikasi OAuth, webhook handling, dan chatbot cerdas untuk operasi marketplace.

## 🚀 Fitur Utama

### 🔐 Keamanan & Autentikasi
- **Integrasi OAuth 2.0**: Alur OAuth TikTok Shop yang lengkap
- **HMAC-SHA256 Signing**: Penandatanganan API request yang aman
- **Manajemen Token**: Refresh token otomatis dan penyimpanan
- **Verifikasi Webhook**: Validasi signature webhook yang aman

### 📦 Integrasi TikTok Shop
- **Manajemen Produk**: Kategori, listing, pencarian, dan detail produk
- **Manajemen Pesanan**: Tracking pesanan, update status, dan statistik
- **Webhook Real-time**: Event pesanan, update produk, dan notifikasi
- **API Client Lengkap**: Fully async dengan error handling dan retry logic

### 🤖 Chatbot Cerdas & Sistem Chat Terintegrasi
- **Engine Rule-based**: Pattern matching cerdas untuk query marketplace
- **Multi-intent Support**: Status pesanan, inquiry produk, pembatalan
- **Manajemen Sesi**: Percakapan dengan context-aware
- **Arsitektur LLM-ready**: Mudah upgrade ke integrasi GPT/Claude
- **Sistem Feedback**: Rating user dan tracking improvement
- **💬 Unified Chat System**: **FITUR BARU** - Menggabungkan chat TikTok Shop dengan chatbot engine
- **⏰ Response Timing**: Delay yang dapat dikonfigurasi (5 detik - 1 jam) untuk respons yang natural
- **🎯 Manual Override**: Kemampuan mengirim balasan manual dan membatalkan auto-reply
- **📊 Smart Scheduling**: Sistem penjadwalan respons dengan randomisasi waktu

### 🏗️ Arsitektur Production-Ready
- **Async/Await**: Operasi asynchronous penuh
- **Integrasi Database**: SQLite dengan aiosqlite (upgradeable ke PostgreSQL)
- **Error Handling**: Logging dan manajemen error yang komprehensif
- **Clean Code**: Desain modular dengan separation of concerns

## 📁 Project Structure

```
apimarketplace/
├── app/
│   ├── __init__.py
│   ├── settings.py              # Pydantic settings & environment config
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py          # Pydantic models & data structures
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py            # OAuth 2.0 & token management
│   │   ├── products.py        # Product catalog & inventory
│   │   ├── orders.py          # Order processing & tracking
│   │   ├── webhook.py         # TikTok Shop webhook handlers
│   │   ├── chat.py            # Unified chat system endpoints
│   │   └── chatbot.py         # Chatbot query & session management
│   ├── services/
│   │   ├── __init__.py
│   │   ├── tiktok_client.py   # TikTok Shop API integration client
│   │   ├── chatbot_engine.py  # Rule-based chatbot processing
│   │   └── chat_manager.py    # Unified chat system manager
│   ├── storage/
│   │   ├── __init__.py
│   │   └── storage.py         # Database operations & data persistence
│   └── utils/
│       ├── __init__.py
│       └── tiktok_helpers.py  # HMAC signing & utility functions
├── main.py                    # FastAPI application entry point
├── requirements.txt           # Python dependencies
├── start.bat                  # Windows startup script
├── start.sh                   # Unix/Linux startup script
├── .env.example              # Environment variables template
└── README.md                 # Comprehensive documentation
```

### 🔧 **Key Files Explained:**

| **File** | **Purpose** | **Key Features** |
|----------|-------------|------------------|
| **`chat_manager.py`** | 🤖 Unified chat orchestrator | Auto-reply scheduling, manual override, delay management |
| **`tiktok_client.py`** | 🔌 TikTok Shop API wrapper | OAuth handling, API calls, webhook verification |
| **`chatbot_engine.py`** | 🧠 Intelligent response engine | Intent detection, context awareness, response generation |
| **`chat.py`** | 🌐 Chat REST API endpoints | Enable/disable auto-reply, manual messaging, statistics |
| **`storage.py`** | 💾 Data persistence layer | Token storage, chat history, session management |
| **`settings.py`** | ⚙️ Configuration management | Environment variables, app settings, validation |

## ⚡ Quick Start

### 1. Prerequisites
- Python 3.8+
- TikTok Shop Developer Account
- App Key and App Secret from TikTok Shop

### 2. Installation

```bash
# Clone the repository
git clone <your-repository>
cd apimarketplace

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Upgrade pip dan install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 💡 **Quick Start dengan Startup Scripts:**

**Windows (Recommended):**
```batch
# Jalankan start.bat untuk setup otomatis
start.bat
```

**Unix/Linux/macOS:**
```bash
# Berikan permission dan jalankan
chmod +x start.sh
./start.sh
```

**Manual Start:**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your credentials
notepad .env  # Windows
nano .env     # macOS/Linux
```

**Required Environment Variables:**
```env
# TikTok Shop API Configuration
TIKTOK_SHOP_APP_KEY=your_app_key_here
TIKTOK_SHOP_APP_SECRET=your_app_secret_here
TIKTOK_SHOP_BASE_URL=https://open-api.tiktokglobalshop.com
TIKTOK_SHOP_API_VERSION=202309

# OAuth Configuration
REDIRECT_URI=http://localhost:8000/auth/tiktok/callback

# Application Configuration
SECRET_KEY=your-secret-key-change-this-in-production
DEBUG=True
DATABASE_URL=sqlite:///./tiktok_shop_mvp.db

# Webhook Configuration
WEBHOOK_SECRET=your_webhook_secret_here

# 🆕 Chat System Configuration
CHAT_DEFAULT_MIN_DELAY=30
CHAT_DEFAULT_MAX_DELAY=180
CHAT_MAX_PENDING_RESPONSES=100
CHAT_SESSION_TIMEOUT_MINUTES=60

# 🆕 Chatbot Configuration
CHATBOT_CONFIDENCE_THRESHOLD=0.7
CHATBOT_MAX_SESSIONS=1000
CHATBOT_DEFAULT_LANGUAGE=id

# Server Configuration
HOST=0.0.0.0
PORT=8000
WORKERS=1

# 🆕 Logging Configuration
LOG_LEVEL=INFO
LOG_FILE=logs/app.log
```

### 📝 **Environment Variables Explanation:**

| **Category** | **Variable** | **Purpose** | **Default** |
|--------------|--------------|-------------|-------------|
| **TikTok API** | `TIKTOK_SHOP_APP_KEY` | App identifier dari TikTok Shop | - |
| **TikTok API** | `TIKTOK_SHOP_APP_SECRET` | Secret key untuk signing | - |
| **Chat System** | `CHAT_DEFAULT_MIN_DELAY` | Min delay auto-reply (detik) | 30 |
| **Chat System** | `CHAT_DEFAULT_MAX_DELAY` | Max delay auto-reply (detik) | 180 |
| **Chatbot** | `CHATBOT_CONFIDENCE_THRESHOLD` | Minimum confidence untuk respons | 0.7 |
| **Security** | `SECRET_KEY` | Enkripsi token dan session | - |
| **Database** | `DATABASE_URL` | Connection string database | SQLite |

### 4. Run the Application

```bash
# Development mode
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Or using Python
python main.py
```

### 5. Access the API

| **Service** | **URL** | **Description** |
|-------------|---------|------------------|
| **📚 Swagger UI** | http://localhost:8000/docs | Interactive API documentation |
| **📄 ReDoc** | http://localhost:8000/redoc | Alternative API docs |
| **❤️ Health Check** | http://localhost:8000/health | System status & uptime |
| **🔍 API Status** | http://localhost:8000/ | Welcome & basic info |
| **🚫 Admin Panel** | http://localhost:8000/admin | Database & system management |

### 🔗 **Quick Health Check:**
```bash
# Cek semua service status
curl -s http://localhost:8000/health | jq

# Expected response:
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0",
  "services": {
    "database": "connected",
    "tiktok_api": "ready",
    "chat_manager": "active",
    "chatbot_engine": "loaded"
  }
}
```

## 🔗 API Endpoints

### Authentication Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/auth/tiktok/authorize-url` | Generate OAuth authorization URL |
| `GET` | `/auth/tiktok/callback` | Handle OAuth callback |
| `POST` | `/auth/tiktok/exchange-token` | Manual token exchange |
| `POST` | `/auth/tiktok/refresh-token` | Refresh access token |
| `DELETE` | `/auth/tiktok/revoke/{shop_id}` | Revoke shop tokens |
| `GET` | `/auth/tiktok/status/{shop_id}` | Check auth status |

### Product Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/products/categories/{shop_id}` | Get product categories |
| `GET` | `/products/list/{shop_id}` | Get product list |
| `GET` | `/products/{shop_id}/{product_id}` | Get product details |
| `GET` | `/products/search/{shop_id}` | Search products |

### Order Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/orders/list/{shop_id}` | Get order list |
| `GET` | `/orders/{shop_id}/{order_id}` | Get order details |
| `GET` | `/orders/status/{shop_id}/{order_id}` | Get order status |
| `GET` | `/orders/search/{shop_id}` | Search orders |
| `GET` | `/orders/stats/{shop_id}` | Get order statistics |

### Webhook Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/webhook/tiktok/order` | Receive order webhooks |
| `POST` | `/webhook/tiktok/general` | Receive general webhooks |
| `GET` | `/webhook/events` | Get webhook events |
| `POST` | `/webhook/events/{event_id}/process` | Mark event processed |
| `GET` | `/webhook/health` | Webhook health check |

### Chatbot Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/chatbot/query` | Process chatbot query |
| `GET` | `/chatbot/session/{session_id}` | Get chat session |
| `DELETE` | `/chatbot/session/{session_id}` | Clear chat session |
| `GET` | `/chatbot/sessions` | List chat sessions |
| `GET` | `/chatbot/intents` | Get supported intents |
| `POST` | `/chatbot/feedback` | Submit feedback |
| `GET` | `/chatbot/health` | Chatbot health check |

### TikTok Shop Chat Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/chat/conversations/{shop_id}` | Get conversation list |
| `GET` | `/chat/messages/{shop_id}/{conversation_id}` | Get conversation messages |
| `POST` | `/chat/send-message/{shop_id}` | Send message to conversation |
| `POST` | `/chat/mark-read/{shop_id}` | Mark message as read |
| `GET` | `/chat/unread/{shop_id}` | Get unread conversations |
| `POST` | `/chat/auto-reply/{shop_id}` | Send auto-reply |
| `GET` | `/chat/stats/{shop_id}` | Get chat statistics |
| `POST` | `/chat/auto-reply/enable/{shop_id}` | Enable unified auto-reply with delay config |
| `POST` | `/chat/auto-reply/disable/{shop_id}` | Disable auto-reply |
| `POST` | `/chat/auto-reply/process/{shop_id}` | Process unread messages |
| `GET` | `/chat/auto-reply/status/{shop_id}` | Get comprehensive auto-reply status |
| `POST` | `/chat/send-manual-reply/{shop_id}` | Send manual reply (overrides auto-reply) |
| `POST` | `/chat/configure-delay/{shop_id}` | Configure response timing |
| `GET` | `/chat/conversation-context/{shop_id}/{conversation_id}` | Get conversation with chatbot context |
| `POST` | `/chat/cancel-pending/{shop_id}/{conversation_id}` | Cancel pending auto-reply |
| `GET` | `/chat/pending-responses/{shop_id}` | Get all pending responses |

## 🤖 **Chatbot Engine Usage Examples**

### 🔍 **1. Cek Status Pesanan**
```bash
curl -X POST "http://localhost:8000/chatbot/query?shop_id=YOUR_SHOP_ID" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Bagaimana status pesanan ORD123456?",
    "session_id": "customer_001"
  }'
```

**Response:**
```json
{
  "message": "Pesanan ORD123456 sudah dikirim! 🚚\nStatus: Dalam pengiriman\nETA: 2-3 hari\nResi: JNE234567890",
  "session_id": "customer_001",
  "intent": "order_status",
  "confidence": 0.95,
  "suggestions": [
    "Lacak paket dengan nomor resi",
    "Hubungi kurir untuk update lokasi",
    "Lihat detail pesanan lengkap"
  ]
}
```

### 🛍️ **2. Pencarian Produk**
```bash
curl -X POST "http://localhost:8000/chatbot/query?shop_id=YOUR_SHOP_ID" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Ada iPhone 15 ready stock?",
    "session_id": "customer_002"
  }'
```

**Response:**
```json
{
  "message": "iPhone 15 tersedia! 📱\n\n📱 iPhone 15 128GB - Rp 13.999.000 (Stock: 5)\n📱 iPhone 15 256GB - Rp 15.499.000 (Stock: 3)\n📱 iPhone 15 512GB - Rp 17.999.000 (Stock: 2)\n\nSemua garansi resmi 1 tahun! Mau pesan yang mana?",
  "session_id": "customer_002",
  "intent": "product_inquiry",
  "confidence": 0.88,
  "suggestions": [
    "Lihat detail spesifikasi iPhone 15",
    "Bandingkan dengan iPhone 14",
    "Cek promo dan cicilan tersedia"
  ]
}
```

### ❓ **3. Bantuan Umum**
```bash
curl -X POST "http://localhost:8000/chatbot/query" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Halo, saya butuh bantuan",
    "session_id": "customer_003"
  }'
```

**Response:**
```json
{
  "message": "Halo! Selamat datang di toko kami! 😊\n\nSaya bisa bantu dengan:\n• Cek status pesanan\n• Info produk dan stock\n• Proses return/refund\n• Keluhan dan saran\n\nAda yang bisa saya bantu hari ini?",
  "session_id": "customer_003",
  "intent": "general_help",
  "confidence": 0.92,
  "suggestions": [
    "Cek pesanan saya",
    "Lihat produk terbaru",
    "Hubungi customer service"
  ]
}
```

### 🔄 **4. Proses Pembatalan Pesanan**
```bash
curl -X POST "http://localhost:8000/chatbot/query?shop_id=YOUR_SHOP_ID" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Saya mau cancel order ORD789012",
    "session_id": "customer_004"
  }'
```

**Response:**
```json
{
  "message": "Untuk pembatalan pesanan ORD789012:\n\nℹ️ Status saat ini: Menunggu konfirmasi\n✅ Bisa dibatalkan (belum diproses)\n\nApakah Anda yakin ingin membatalkan?\nRefund akan diproses 1-3 hari kerja.",
  "session_id": "customer_004",
  "intent": "order_cancellation",
  "confidence": 0.91,
  "suggestions": [
    "Ya, batalkan pesanan",
    "Tidak, lanjutkan pesanan",
    "Ubah alamat pengiriman"
  ]
}
```

## 💬 Sistem Chat TikTok Shop Terintegrasi

### 📖 **Cara Kerja Sistem Chat Unified**

Sistem ini menggabungkan **chat TikTok Shop** dengan **chatbot engine** internal untuk memberikan respons otomatis yang natural dan cerdas:

1. **📥 Pesan Masuk**: Sistem mengambil pesan dari conversation TikTok Shop
2. **🤖 Proses Chatbot**: Pesan diproses oleh chatbot engine untuk mendapatkan respons yang contextual
3. **⏰ Delay Natural**: Respons dikirim dengan delay 30-180 detik (dapat dikonfigurasi) agar terasa natural
4. **👤 Manual Override**: Operator dapat mengirim balasan manual kapan saja dan membatalkan auto-reply

---

### 🔧 **Setup Awal - Mengaktifkan Auto-Reply**

**Aktifkan dengan Chatbot Engine (Recommended):**
```bash
curl -X POST "http://localhost:8000/chat/auto-reply/enable/YOUR_SHOP_ID?use_chatbot=true&min_delay_seconds=30&max_delay_seconds=180&manual_override=true"
```

**Aktifkan dengan Template Sederhana:**
```bash
curl -X POST "http://localhost:8000/chat/auto-reply/enable/YOUR_SHOP_ID?use_chatbot=false&min_delay_seconds=60&max_delay_seconds=60&manual_override=true"
```

**Response:**
```json
{
  "success": true,
  "message": "Unified auto-reply enabled for shop YOUR_SHOP_ID",
  "config": {
    "use_chatbot": true,
    "min_delay_seconds": 30,
    "max_delay_seconds": 180,
    "manual_override": true
  }
}
```

---

### 📋 **Operasi Chat Dasar**

**1. Lihat Daftar Conversation:**
```bash
curl -X GET "http://localhost:8000/chat/conversations/YOUR_SHOP_ID?page_size=20"
```

**2. Lihat Pesan dalam Conversation:**
```bash
curl -X GET "http://localhost:8000/chat/messages/YOUR_SHOP_ID/CONVERSATION_ID"
```

**3. Kirim Pesan Manual ke Conversation:**
```bash
curl -X POST "http://localhost:8000/chat/send-message/YOUR_SHOP_ID" \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "CONVERSATION_ID",
    "message_content": "Halo! Ada yang bisa saya bantu?",
    "message_type": "text"
  }'
```

---

### ⚡ **Auto-Reply Management**

**4. Proses Pesan Belum Dibaca (Trigger Auto-Reply):**
```bash
curl -X POST "http://localhost:8000/chat/auto-reply/process/YOUR_SHOP_ID?max_conversations=10"
```

**Response saat ada pesan yang diproses:**
```json
{
  "status": "scheduled",
  "delay_seconds": 127,
  "scheduled_time": "2024-01-15T14:30:00Z",
  "message": "Auto-reply scheduled with 127s delay"
}
```

**5. Kirim Balasan Manual (Override Auto-Reply):**
```bash
curl -X POST "http://localhost:8000/chat/send-manual-reply/YOUR_SHOP_ID?conversation_id=CONV_ID&message=Terima%20kasih%20sudah%20menghubungi.%20Ada%20yang%20bisa%20dibantu?&cancel_auto_reply=true"
```

**6. Lihat Status Auto-Reply:**
```bash
curl -X GET "http://localhost:8000/chat/auto-reply/status/YOUR_SHOP_ID"
```

**Response:**
```json
{
  "auto_reply_enabled": true,
  "use_chatbot": true,
  "min_delay_seconds": 30,
  "max_delay_seconds": 180,
  "manual_override": true,
  "pending_responses_count": 2
}
```

---

### 🔧 **Konfigurasi Lanjutan**

**7. Atur Waktu Delay Response:**
```bash
curl -X POST "http://localhost:8000/chat/configure-delay/YOUR_SHOP_ID?min_delay_seconds=45&max_delay_seconds=300&randomize=true"
```

**8. Lihat Respons yang Sedang Dijadwalkan:**
```bash
curl -X GET "http://localhost:8000/chat/pending-responses/YOUR_SHOP_ID"
```

**Response:**
```json
{
  "shop_id": "YOUR_SHOP_ID",
  "pending_count": 2,
  "pending_responses": {
    "conv_456": {
      "reply_message": "Halo! Saya bisa bantu cek status pesanan Anda...",
      "original_message": "Dimana pesanan saya?",
      "delay_seconds": 95,
      "time_remaining_seconds": 45,
      "status": "scheduled"
    }
  }
}
```

**9. Batalkan Auto-Reply Tertunda:**
```bash
curl -X POST "http://localhost:8000/chat/cancel-pending/YOUR_SHOP_ID/CONVERSATION_ID"
```

**10. Matikan Auto-Reply:**
```bash
curl -X POST "http://localhost:8000/chat/auto-reply/disable/YOUR_SHOP_ID"
```

---

### 📊 **Monitoring & Statistik**

**11. Statistik Chat:**
```bash
curl -X GET "http://localhost:8000/chat/stats/YOUR_SHOP_ID"
```

**Response:**
```json
{
  "total_conversations": 45,
  "unread_conversations": 3,
  "messages_sent_today": 12,
  "auto_replies_sent": 8,
  "manual_replies_sent": 4,
  "average_response_time_seconds": 145
}
```

---

## 🎯 **Skenario Penggunaan Praktis**

### **📱 Skenario 1: Customer Bertanya Status Pesanan**

**1. Customer mengirim pesan:**
```
"Halo, dimana pesanan saya dengan nomor ORD123456?"
```

**2. Sistem memproses otomatis:**
- Chatbot engine menganalisis pesan → Deteksi intent: "order_status"
- Sistem mencari data pesanan ORD123456 di database
- Respons dijadwalkan dengan delay 85 detik (random antara 30-180s)

**3. Respons otomatis dikirim:**
```
"Halo! Pesanan ORD123456 Anda sudah dikirim pada 15 Jan 2024. 
Estimasi tiba: 17 Jan 2024. Nomor resi: JNE123456789.
Ada yang bisa saya bantu lagi?"
```

---

### **🛒 Skenario 2: Customer Cari Produk**

**1. Customer bertanya:**
```
"Apakah ada iPhone 15 yang ready stock?"
```

**2. Sistem respons otomatis:**
- Intent detection: "product_inquiry" 
- Search produk dengan keyword "iPhone 15"
- Delay 45 detik kemudian kirim respons

**3. Respons:**
```
"iPhone 15 tersedia! 
📱 iPhone 15 128GB - Rp 13.999.000 (Stock: 5)
📱 iPhone 15 256GB - Rp 15.499.000 (Stock: 3)
Mau order yang mana kak?"
```

---

### **👤 Skenario 3: Manual Override**

**1. Operator melihat pending response:**
```bash
curl -X GET "http://localhost:8000/chat/pending-responses/SHOP123"
```

**2. Operator kirim balasan manual:**
```bash
curl -X POST "http://localhost:8000/chat/send-manual-reply/SHOP123?conversation_id=conv_789&message=Maaf%20kak,%20produk%20sedang%20kosong.%20Restock%20minggu%20depan&cancel_auto_reply=true"
```

**3. Auto-reply tertunda dibatalkan otomatis, pesan manual terkirim**

---

## 🛠️ **Keunggulan Sistem Unified Chat**

### **✅ Fitur Utama:**

| **Fitur** | **Deskripsi** | **Manfaat** |
|-----------|---------------|-------------|
| **🤖 AI-Powered Response** | Chatbot engine yang cerdas | Respons contextual dan akurat |
| **⏰ Natural Timing** | Delay 30-180 detik (random) | Percakapan terasa natural, tidak robotic |
| **👤 Manual Override** | Operator bisa ambil alih kapan saja | Kontrol penuh untuk kasus khusus |
| **📊 Order Integration** | Otomatis cek status pesanan | Customer langsung dapat info terbaru |
| **🛒 Product Search** | Search produk real-time | Bantu customer temukan produk |
| **📈 Analytics** | Tracking performa chat | Monitor efektivitas sistem |
| **⚡ Real-time** | Webhook integration | Update instant dari TikTok Shop |

### **⚙️ Konfigurasi Fleksibel:**

```bash
# Respons cepat untuk produk urgent
curl -X POST "http://localhost:8000/chat/configure-delay/SHOP123?min_delay_seconds=5&max_delay_seconds=30"

# Respons santai untuk support umum  
curl -X POST "http://localhost:8000/chat/configure-delay/SHOP123?min_delay_seconds=60&max_delay_seconds=300"

# Mode manual only (matikan auto-reply)
curl -X POST "http://localhost:8000/chat/auto-reply/disable/SHOP123"
```

## 🔧 OAuth Flow

### Step 1: Get Authorization URL
```bash
curl -X GET "http://localhost:8000/auth/tiktok/authorize-url"
```

**Response:**
```json
{
  "authorize_url": "https://services.tiktokshop.com/open/authorize?app_key=...&state=...&redirect_uri=...",
  "state": "random_state_string"
}
```

### Step 2: User Authorization
Direct user to the `authorize_url` where they'll approve your app access.

### Step 3: Handle Callback
TikTok Shop redirects to your callback URL with `auth_code` and `state`.

### Step 4: Exchange Token
```bash
curl -X POST "http://localhost:8000/auth/tiktok/exchange-token" \
  -H "Content-Type: application/json" \
  -d '{
    "auth_code": "received_auth_code",
    "state": "state_from_step_1"
  }'
```

## 📊 Example API Responses

### Product List Response
```json
{
  "products": [
    {
      "product_id": "123456",
      "product_name": "iPhone 15 Pro",
      "description": "Latest iPhone model",
      "category_id": "electronics",
      "price": 999.99,
      "stock_quantity": 50,
      "status": "active",
      "created_time": "2024-01-15T10:30:00Z"
    }
  ],
  "total_count": 1,
  "has_more": false
}
```

### Order Details Response
```json
{
  "order_id": "ORD123456",
  "order_status": "shipped",
  "total_amount": 1299.98,
  "currency": "USD",
  "buyer_name": "John Doe",
  "buyer_email": "john@example.com",
  "items": [
    {
      "product_id": "123456",
      "product_name": "iPhone 15 Pro",
      "quantity": 1,
      "price": 999.99,
      "total_amount": 999.99
    }
  ],
  "created_time": "2024-01-15T14:30:00Z",
  "updated_time": "2024-01-16T09:15:00Z"
}
```

### 🤖 **Chatbot Response Example**
```json
{
  "message": "Pesanan ORD123456 sudah dikirim! 🚚\nTotal: Rp 1.299.000\nDibuat: 15 Jan 2024, 14:30\nETA: 17 Jan 2024\nResi: JNE987654321",
  "session_id": "session_customer001",
  "intent": "order_status",
  "confidence": 0.95,
  "context": {
    "order_id": "ORD123456",
    "customer_name": "John Doe",
    "last_inquiry": "status_check"
  },
  "suggestions": [
    "Lacak paket dengan resi JNE987654321",
    "Cek pesanan lain saya",
    "Hubungi customer service",
    "Rate pengalaman belanja"
  ],
  "metadata": {
    "response_time_ms": 245,
    "data_sources": ["orders_api", "shipping_api"],
    "fallback_used": false
  }
}
```

## 🔒 **Security Best Practices**

### **1. 🔐 Environment & Secrets Management**
```bash
# ❌ NEVER commit .env files
echo ".env" >> .gitignore
echo "*.env" >> .gitignore

# ✅ Use strong secrets (32+ characters)
SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
WEBHOOK_SECRET=$(python -c "import secrets; print(secrets.token_hex(32))")

# ✅ Rotate secrets regularly (monthly)
# Set reminder untuk rotasi credential tiap 30 hari
```

### **2. 🌍 HTTPS in Production**
```env
# Production settings - WAJIB HTTPS
REDIRECT_URI=https://yourdomain.com/auth/tiktok/callback
WEBHOOK_URL=https://yourdomain.com/webhook/tiktok/order
DEBUG=False
SECURE_COOKIES=True
```

### **3. 💾 Database Security**
```env
# ✅ Production database
DATABASE_URL=postgresql://user:strong_password@localhost:5432/tiktok_shop_prod

# ✅ Enable SSL connection
DATABASE_SSL_MODE=require
DATABASE_SSL_CERT=/path/to/client-cert.pem
```

### **4. ⏱️ Rate Limiting untuk Chat System**
```python
# Implementasi rate limiting khusus chat
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

# Rate limits per endpoint
CHAT_LIMITS = {
    "/chat/send-message": "10/minute",      # Max 10 pesan per menit
    "/chatbot/query": "20/minute",          # Max 20 query per menit  
    "/chat/auto-reply/process": "5/minute", # Max 5 batch process per menit
}

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100/hour"]  # Global limit
)
```

### **5. 🛑 Chat Security Measures**
```python
# Validasi input untuk mencegah injection
def sanitize_chat_message(message: str) -> str:
    # Remove potential malicious content
    import re
    message = re.sub(r'[<>"\'\\\/]', '', message)
    return message[:500]  # Max 500 characters

# Enkripsi sensitive data
from cryptography.fernet import Fernet
encryption_key = Fernet.generate_key()
cipher_suite = Fernet(encryption_key)

# Encrypt customer data
encrypted_data = cipher_suite.encrypt(customer_info.encode())
```

### **6. 🔍 Monitoring & Alerts**
```python
# Log semua aktivitas chat untuk audit
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/chat_security.log'),
        logging.StreamHandler()
    ]
)

# Alert untuk aktivitas mencurigakan
def detect_suspicious_activity(shop_id: str, message_count: int):
    if message_count > 100:  # Threshold per jam
        logging.warning(f"Suspicious activity detected for shop {shop_id}")
        # Send alert to admin
```

---

## 📋 **Panduan Implementasi Step-by-Step**

### **🚀 Langkah 1: Setup Awal (5 menit)**

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Setup environment
cp .env.example .env
# Edit .env dengan kredensial TikTok Shop Anda

# 3. Jalankan aplikasi
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### **🔐 Langkah 2: OAuth Setup (10 menit)**

```bash
# 1. Dapatkan authorization URL
curl -X GET "http://localhost:8000/auth/tiktok/authorize-url"

# 2. User approve di browser
# 3. Exchange auth code untuk token
curl -X POST "http://localhost:8000/auth/tiktok/exchange-token" \
  -H "Content-Type: application/json" \
  -d '{"auth_code": "YOUR_AUTH_CODE", "state": "YOUR_STATE"}'
```

### **💬 Langkah 3: Aktivasi Chat System (2 menit)**

```bash
# Aktifkan unified auto-reply
curl -X POST "http://localhost:8000/chat/auto-reply/enable/YOUR_SHOP_ID?use_chatbot=true&min_delay_seconds=30&max_delay_seconds=180&manual_override=true"
```

### **✅ Langkah 4: Testing (5 menit)**

```bash
# 1. Cek conversation
curl -X GET "http://localhost:8000/chat/conversations/YOUR_SHOP_ID"

# 2. Simulasi pesan customer baru
curl -X POST "http://localhost:8000/chat/auto-reply/process/YOUR_SHOP_ID"

# 3. Monitor pending responses
curl -X GET "http://localhost:8000/chat/pending-responses/YOUR_SHOP_ID"
```

---

## 📈 Scaling ke Production

### **1. Database Migration**
Replace SQLite dengan PostgreSQL:
```env
DATABASE_URL=postgresql://user:password@localhost/tiktok_shop_db
```

### **2. Redis untuk Session Management**
Ganti in-memory storage:
```python
import redis
redis_client = redis.Redis(host='localhost', port=6379, db=0)
```

### **3. Background Tasks dengan Celery**
Tambah Celery untuk webhook processing:
```python
from celery import Celery
celery = Celery('tiktok_shop_mvp')
```

### **4. Upgrade ke LLM (OpenAI/Claude)**
Tingkatkan chatbot dengan AI:
```python
from app.services.chatbot_engine import create_chatbot
chatbot_engine = create_chatbot("llm", api_key="your-openai-key")
```

### **5. Load Balancing & Monitoring**
```bash
# Docker deployment
docker build -t tiktok-shop-api .
docker run -p 8000:8000 tiktok-shop-api

# Nginx reverse proxy
# Prometheus monitoring
# Redis cluster untuk high availability
```

---

## 🐛 **Troubleshooting & FAQ**

### **❓ Masalah Umum & Solusi**

#### **🔐 1. OAuth Callback Error**
```bash
# Problem: Callback URL tidak cocok
# Solution: Pastikan REDIRECT_URI sama dengan setting TikTok Shop
REDIRECT_URI=https://yourdomain.com/auth/tiktok/callback

# Cek status OAuth:
curl -X GET "http://localhost:8000/auth/tiktok/status/YOUR_SHOP_ID"
```

#### **🔑 2. Signature Verification Failed**
```bash
# Problem: HMAC signature tidak valid
# Solution: Periksa APP_SECRET dan sinkronisasi waktu
# Cek dengan:
curl -X GET "http://localhost:8000/health"
```

#### **⏰ 3. Token Expired Errors**
```bash
# Tokens otomatis refresh, tapi jika gagal:
curl -X POST "http://localhost:8000/auth/tiktok/refresh-token"

# Jika masih error, re-authenticate:
curl -X GET "http://localhost:8000/auth/tiktok/authorize-url"
```

#### **💬 4. Auto-Reply Tidak Berjalan**
```bash
# Cek status auto-reply:
curl -X GET "http://localhost:8000/chat/auto-reply/status/YOUR_SHOP_ID"

# Aktifkan kembali jika disabled:
curl -X POST "http://localhost:8000/chat/auto-reply/enable/YOUR_SHOP_ID?use_chatbot=true"

# Cek pending responses:
curl -X GET "http://localhost:8000/chat/pending-responses/YOUR_SHOP_ID"
```

#### **🔄 5. Webhook Tidak Menerima Events**
```bash
# Verifikasi webhook URL di TikTok Shop dashboard
# Pastikan endpoint bisa diakses dari internet
curl -X GET "http://localhost:8000/webhook/health"

# Cek webhook events:
curl -X GET "http://localhost:8000/webhook/events"
```

---

### **🔍 Debug Mode & Monitoring**

#### **Enable Logging Detail:**
```env
DEBUG=True
LOG_LEVEL=DEBUG
```

#### **Health Checks Lengkap:**
```bash
# System health
curl http://localhost:8000/health

# Webhook status  
curl http://localhost:8000/webhook/health

# Chatbot engine status
curl http://localhost:8000/chatbot/health

# Chat system status
curl http://localhost:8000/chat/auto-reply/status/YOUR_SHOP_ID
```

#### **Performance Monitoring:**
```bash
# Chat statistics
curl http://localhost:8000/chat/stats/YOUR_SHOP_ID

# System load (jika ada)
curl http://localhost:8000/system/stats
```

---

### **💡 Tips Optimasi**

#### **1. Response Time:**
```bash
# Untuk respons lebih cepat:
curl -X POST "http://localhost:8000/chat/configure-delay/YOUR_SHOP_ID?min_delay_seconds=5&max_delay_seconds=30"

# Untuk respons lebih natural:
curl -X POST "http://localhost:8000/chat/configure-delay/YOUR_SHOP_ID?min_delay_seconds=60&max_delay_seconds=300"
```

#### **2. Chatbot Accuracy:**
```bash
# Cek intent detection:
curl -X POST "http://localhost:8000/chatbot/query" \
  -H "Content-Type: application/json" \
  -d '{"message": "status pesanan saya", "session_id": "test"}'

# Review feedback:
curl -X GET "http://localhost:8000/chatbot/feedback"
```

#### **3. Memory Usage:**
```bash
# Clear old sessions (untuk development):
curl -X DELETE "http://localhost:8000/chatbot/sessions/cleanup?older_than_hours=24"
```

## 🚀 **Production Deployment**

### **🐳 Docker Multi-Stage Build (Recommended)**
```dockerfile
# Stage 1: Build stage
FROM python:3.11-slim as builder

WORKDIR /app
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Stage 2: Production stage  
FROM python:3.11-slim

# Create non-root user for security
RUN useradd --create-home --shell /bin/bash app
USER app
WORKDIR /home/app

# Copy dependencies from builder stage
COPY --from=builder /root/.local /home/app/.local
ENV PATH=/home/app/.local/bin:$PATH

# Copy application code
COPY --chown=app:app . .

# Create logs directory
RUN mkdir -p logs

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Run with multiple workers for production
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### **🔧 Docker Compose untuk Full Stack**
```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  app:
    build: .
    restart: unless-stopped
    environment:
      - DATABASE_URL=postgresql://postgres:${DB_PASSWORD}@db:5432/tiktok_shop
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis
    networks:
      - app-network

  db:
    image: postgres:15-alpine
    restart: unless-stopped
    environment:
      - POSTGRES_DB=tiktok_shop
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - app-network

  redis:
    image: redis:7-alpine
    restart: unless-stopped
    command: redis-server --appendonly yes
    volumes:
      - redis_data:/data
    networks:
      - app-network

  nginx:
    image: nginx:alpine
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
      - ./ssl:/etc/nginx/ssl
    depends_on:
      - app
    networks:
      - app-network

volumes:
  postgres_data:
  redis_data:

networks:
  app-network:
    driver: bridge
```

### **🌐 Nginx Production Configuration**
```nginx
# nginx.conf
events {
    worker_connections 1024;
}

http {
    upstream app {
        server app:8000;
    }
    
    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=chat:10m rate=5r/s;
    
    server {
        listen 80;
        server_name yourdomain.com;
        
        # Redirect HTTP to HTTPS
        return 301 https://$server_name$request_uri;
    }
    
    server {
        listen 443 ssl http2;
        server_name yourdomain.com;
        
        # SSL configuration
        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256;
        
        # Security headers
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-XSS-Protection "1; mode=block" always;
        
        # API endpoints with rate limiting
        location /api/ {
            limit_req zone=api burst=20 nodelay;
            proxy_pass http://app;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
        
        # Chat endpoints dengan limit lebih ketat
        location /chat/ {
            limit_req zone=chat burst=10 nodelay;
            proxy_pass http://app;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
        
        # Webhook endpoints
        location /webhook/ {
            proxy_pass http://app;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
        
        # Default location
        location / {
            proxy_pass http://app;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }
}
```

### **🚀 Deployment Commands**
```bash
# Build dan deploy
docker-compose -f docker-compose.prod.yml up --build -d

# Check status
docker-compose -f docker-compose.prod.yml ps

# Monitor logs
docker-compose -f docker-compose.prod.yml logs -f app

# Scale aplikasi
docker-compose -f docker-compose.prod.yml up --scale app=3 -d

# Database migration
docker-compose -f docker-compose.prod.yml exec app python -m alembic upgrade head

# Backup database
docker-compose -f docker-compose.prod.yml exec db pg_dump -U postgres tiktok_shop > backup_$(date +%Y%m%d).sql
```

---

## 🎓 **Tutorial Lengkap untuk Pemula**

### **📚 Memahami Alur Kerja Sistem**

```mermaid
graph TD
    A[Customer kirim pesan di TikTok Shop] --> B[Webhook terima notifikasi]
    B --> C[Sistem ambil pesan dari TikTok Shop API]
    C --> D[Chatbot Engine proses pesan]
    D --> E[Generate respons contextual]
    E --> F[Schedule respons dengan delay natural]
    F --> G[Kirim respons ke TikTok Shop]
    
    H[Operator lihat pending responses] --> I[Kirim manual reply]
    I --> J[Cancel auto-reply otomatis]
```

### **🔧 Kustomisasi Sesuai Kebutuhan**

#### **Untuk Toko Elektronik:**
```bash
# Respons cepat untuk produk trending
curl -X POST "http://localhost:8000/chat/configure-delay/YOUR_SHOP_ID?min_delay_seconds=10&max_delay_seconds=60"

# Template khusus elektronik di chatbot_engine.py:
# - "Garansi resmi 1 tahun"  
# - "Free ongkir seluruh Indonesia"
# - "COD tersedia"
```

#### **Untuk Toko Fashion:**
```bash
# Respons lebih personal
curl -X POST "http://localhost:8000/chat/configure-delay/YOUR_SHOP_ID?min_delay_seconds=30&max_delay_seconds=120"

# Template fashion-focused:
# - "Size chart tersedia di deskripsi" 
# - "Bisa request warna lain"
# - "Model tinggi/berat untuk referensi"
```

#### **Untuk Toko F&B:**
```bash
# Respons ultra cepat (urgent orders)
curl -X POST "http://localhost:8000/chat/configure-delay/YOUR_SHOP_ID?min_delay_seconds=5&max_delay_seconds=30"

# Template F&B:
# - "Expired date terbaru"
# - "Kemasan aman untuk pengiriman" 
# - "Halal/vegetarian certified"
```

---

## 📞 **Support & Komunitas**

### **🆘 Dapatkan Bantuan:**
- 📖 [TikTok Shop API Documentation](https://partner.tiktokshop.com/docv2)
- 🚀 [FastAPI Documentation](https://fastapi.tiangolo.com/)
- 🐛 **Buka GitHub Issues** untuk bug dan feature requests
- 💬 **Join Discord/Telegram Community** (jika ada)

### **🤝 Contributing:**
1. **Fork** repository ini
2. **Create feature branch**: `git checkout -b feature-amazing`
3. **Commit changes**: `git commit -m 'Add amazing feature'`
4. **Push branch**: `git push origin feature-amazing`  
5. **Submit Pull Request**

### **🏆 Hall of Fame Contributors:**
- 👨‍💻 **Backend Architecture**: Senior Python Developer
- 🤖 **Chatbot Engine**: AI/ML Specialist  
- 🎨 **API Design**: FastAPI Expert
- 📱 **TikTok Integration**: E-commerce Integration Specialist

---

## 📄 **License & Legal**

Proyek ini menggunakan **MIT License** - lihat file LICENSE untuk detail lengkap.

### **⚖️ Penggunaan Komersial:**
✅ **Diizinkan:** Gunakan untuk toko online, jual sebagai service, modifikasi  
❌ **Tidak diizinkan:** Claim sebagai karya sendiri tanpa credit

---

## 🙏 **Acknowledgments & Credits**

### **🏢 Technology Partners:**
- **TikTok Shop** - Comprehensive e-commerce API platform
- **FastAPI Team** - Modern, fast Python web framework  
- **Pydantic** - Data validation and settings management
- **Python Community** - Amazing ecosystem dan packages

### **💡 Special Thanks:**
- **Indonesian E-commerce Community** - Feedback dan testing
- **Open Source Contributors** - Bug reports dan feature suggestions
- **TikTok Shop Sellers** - Real-world use cases dan requirements

---

## 🚀 **What's Next? Roadmap 2024-2025**

### **🔜 Coming Soon (Q1 2024):**
- 🧠 **OpenAI GPT Integration** - Upgrade chatbot dengan AI terbaru
- 📊 **Advanced Analytics Dashboard** - Monitoring chat performance  
- 🔄 **Multi-platform Support** - Shopee, Tokopedia integration
- 📱 **Mobile App** - Monitor chat dari smartphone

### **🎯 Future Plans (Q2-Q4 2024):**
- 🌐 **Multi-language Support** - English, Mandarin, etc.
- 🤖 **Voice Message Support** - AI voice replies
- 📈 **ML-powered Insights** - Predictive customer behavior
- ⚡ **Real-time Dashboard** - WebSocket-based live monitoring

### **💰 Enterprise Features:**
- 🏢 **Multi-tenant Architecture** - Manage multiple brands
- 🔐 **Advanced Security** - SSO, RBAC, audit logs
- ☁️ **Cloud Deployment** - AWS, GCP, Azure ready
- 📞 **24/7 Support** - Enterprise SLA

---

## 🎉 **Selamat! Anda Siap Go-Live!**

```bash
# Final checklist sebelum production:
✅ Environment variables configured
✅ OAuth flow tested  
✅ Auto-reply activated
✅ Webhook endpoint accessible
✅ Manual override tested
✅ Monitoring setup
✅ Backup strategy ready

# Deploy ke production:
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

**🎊 Semoga sistem chat Anda meningkatkan penjualan dan kepuasan customer!**

**📧 Questions?** Open GitHub issue atau hubungi development team.

**⭐ Suka project ini?** Jangan lupa **Star** repository dan **Share** ke komunitas e-commerce!