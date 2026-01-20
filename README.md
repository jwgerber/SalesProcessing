# Sales Processing

Transform Square sales data into QuickBooks journal entries.

## Quick Start

### 1. Set up credentials

Copy the example env file and fill in your credentials:

```bash
cp backend/.env.example backend/.env
```

You'll need:
- **Square API credentials** from https://developer.squareup.com/apps
- **Google Sheets service account** with read access to your cash variance sheets

### 2. Get Square credentials

1. Go to https://developer.squareup.com/apps
2. Create a new application (or use existing)
3. Get your **Access Token** from the Credentials tab
4. Get your **Location IDs** from the Locations API or Square Dashboard

### 3. Set up Google Sheets access

1. Go to https://console.cloud.google.com/
2. Create a new project or select existing
3. Enable the Google Sheets API
4. Create a Service Account (IAM & Admin > Service Accounts)
5. Download the JSON key file
6. Share your Google Sheets with the service account email
7. Base64 encode the JSON: `base64 -i service-account.json | tr -d '\n'`
8. Add the encoded string to `.env` as `GOOGLE_SHEETS_CREDENTIALS_BASE64`

### 4. Install dependencies

**Backend:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Frontend:**
```bash
cd frontend
npm install
```

### 5. Run the app

**Option A: Use the dev script**
```bash
./dev.sh
```

**Option B: Run manually**

Terminal 1 (Backend):
```bash
cd backend
source venv/bin/activate
python app.py
```

Terminal 2 (Frontend):
```bash
cd frontend
npm run dev
```

### 6. Open the app

Go to http://localhost:5173

## Usage

1. **Select date range** - Pick start/end dates or use "This Week" / "Last Week"
2. **Fetch data** - Click to pull from Square API and Google Sheets
3. **Review sales** - Check the sales data looks correct
4. **Categorize paid outs** - Assign expense categories to any paid outs
5. **Generate preview** - See the journal entries that will be created
6. **Download CSV** - Export for QuickBooks import

## Data Flow

```
Square API (sales, payments, fees)
         ↓
Google Sheets (cash variance, paid outs)
         ↓
Transform to journal entries
         ↓
QuickBooks CSV export
```

## Files

- `backend/` - Flask API server
  - `square_service.py` - Square API integration
  - `sheets_service.py` - Google Sheets integration
  - `transform_service.py` - Journal entry logic
  - `export_service.py` - CSV generation
  - `local_storage.py` - Settings saved to JSON files
  - `data/` - Local storage directory (created automatically)

- `frontend/` - React UI
  - `src/components/` - UI components
  - `src/context/` - State management
  - `src/services/` - API client

## Troubleshooting

**Square API errors:**
- Check your access token is valid
- Verify location IDs are correct
- Ensure the token has read permissions for Payments and Orders

**Google Sheets errors:**
- Make sure the service account email has access to both sheets
- Check the sheet IDs are correct in .env
- Verify the credentials are properly base64 encoded

**Frontend not loading:**
- Make sure the backend is running on port 5001
- Check browser console for errors
- Try clearing browser cache
