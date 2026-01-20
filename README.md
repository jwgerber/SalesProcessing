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

**Option A: Use the startup script (Recommended)**
```bash
./start.sh
```

This automatically:
- Checks and installs dependencies
- Starts backend on port 5001
- Starts frontend on port 5173
- Saves logs to `logs/` directory

**To stop:**
```bash
./stop.sh
```

**Option B: Run manually**

Terminal 1 (Backend):
```bash
cd backend
python3 app.py
```

Terminal 2 (Frontend):
```bash
cd frontend
npm run dev
```

### 6. Open the app

Go to **http://localhost:5173**

**View logs:**
```bash
tail -f logs/backend.log   # Backend logs
tail -f logs/frontend.log  # Frontend logs
```

## Usage

### Sales Processing

1. **Select date range** - Pick start/end dates or use "This Week" / "Last Week"
2. **Upload Square CSVs** (optional) - For more accurate data including tax and gift cards
3. **Review sales** - Check the sales data looks correct
4. **Check variance** - Review cash variance from Google Sheets
5. **Categorize paid outs** - Assign expense categories to any paid outs
6. **Generate preview** - See the journal entries that will be created
7. **Export** - Download CSV or upload directly to QuickBooks

### Deposit Tracking

Upload Square transfer details CSV to convert deposits into QuickBooks import format.

### QuickBooks Integration (Optional)

Upload journal entries directly to QuickBooks instead of downloading CSV:

1. Get sandbox credentials from https://developer.intuit.com/
2. Add credentials to `backend/.env`:
   ```
   QUICKBOOKS_CLIENT_ID=your_client_id
   QUICKBOOKS_CLIENT_SECRET=your_client_secret
   QUICKBOOKS_ENVIRONMENT=sandbox
   QUICKBOOKS_REDIRECT_URI=http://localhost:5001/api/quickbooks/callback
   ```
3. Go to **Settings** tab and click **"Connect to QuickBooks"**
4. Review **Account Mapping** (auto-mapped, adjust if needed)
5. Return to Sales Processing and click **"Upload to QuickBooks"**

See [QUICKBOOKS_SETUP.md](QUICKBOOKS_SETUP.md) for detailed instructions.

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
  - `deposit_service.py` - Square transfer details parsing
  - `quickbooks_*.py` - QuickBooks Online API integration
  - `local_storage.py` - Settings saved to JSON files
  - `data/` - Local storage directory (created automatically)

- `frontend/` - React UI
  - `src/components/` - UI components
  - `src/context/` - State management
  - `src/services/` - API client

- `start.sh` - Startup script (starts both servers)
- `stop.sh` - Stop script (stops both servers)
- `logs/` - Application logs

## Troubleshooting

**Port already in use:**
```bash
./stop.sh  # Automatically kills processes on ports 5001 and 5173
```

**Square API errors:**
- Check your access token is valid
- Verify location IDs are correct
- Ensure the token has read permissions for Payments and Orders

**Google Sheets errors:**
- Make sure the service account email has access to both sheets
- Check the sheet IDs are correct in .env
- Verify the credentials are properly base64 encoded

**QuickBooks connection issues:**
- Check credentials in `.env` are correct
- Verify redirect URI in Intuit Developer Portal: `http://localhost:5001/api/quickbooks/callback`
- Make sure environment is set to `sandbox` for testing
- See [QUICKBOOKS_SETUP.md](QUICKBOOKS_SETUP.md) for details

**Frontend not loading:**
- Make sure the backend is running on port 5001
- Check browser console for errors (F12)
- Check logs: `tail -f logs/backend.log logs/frontend.log`
- Try clearing browser cache
