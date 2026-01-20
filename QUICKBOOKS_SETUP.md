# QuickBooks Integration Setup Guide

The QuickBooks API integration has been successfully implemented! This guide will walk you through setting up and testing the integration.

## Overview

The integration allows you to:
- Connect to QuickBooks Online via OAuth 2.0
- Automatically map your journal entry accounts to QuickBooks Chart of Accounts
- Upload journal entries directly to QuickBooks (instead of downloading CSV files)
- Manage account mappings with a visual UI

## Setup Steps

### 1. Get QuickBooks Developer Credentials

Start with the **Sandbox environment** for testing:

1. Go to https://developer.intuit.com/
2. Sign in or create a developer account
3. Create a new app:
   - Click "Create an app"
   - Select "QuickBooks Online and Payments"
   - Fill in the app details
4. Get your credentials:
   - Go to "Keys & credentials" tab
   - Copy **Client ID** and **Client Secret**
5. Set up the redirect URI:
   - Add `http://localhost:5000/api/quickbooks/callback` to the Redirect URIs
   - Save the settings

### 2. Update Environment Variables

Edit `backend/.env` and update the QuickBooks section:

```bash
# QuickBooks API
QUICKBOOKS_CLIENT_ID=your_client_id_here
QUICKBOOKS_CLIENT_SECRET=your_client_secret_here
QUICKBOOKS_ENVIRONMENT=sandbox
QUICKBOOKS_REDIRECT_URI=http://localhost:5000/api/quickbooks/callback
```

### 3. Restart the Backend Server

After updating the `.env` file, restart the backend server:

```bash
cd backend
python app.py
```

The server should start without errors if the dependencies are installed correctly.

## Testing the Integration

### Step 1: Connect to QuickBooks

1. Open the app in your browser: http://localhost:5173
2. Go to the **Settings** tab
3. Click **"Connect to QuickBooks"**
4. Sign in to your QuickBooks **Sandbox** account
5. Grant access to the app
6. You should be redirected back with a success message

### Step 2: Configure Account Mapping

After connecting:

1. The Chart of Accounts will be automatically fetched
2. Review the **Account Mapping Panel** on the Settings tab
3. The system will auto-map accounts by matching names
4. Adjust any mappings as needed using the dropdowns
5. Click **"Save Mapping"** when done

**Required Account Mappings:**
- `1140 Square - ACH Holding`
- `1040 QuickBooks Checking`
- `1100 Cash Drawer (Vault)`
- `4030 Gift Cards Redeemed`
- `2100 Gift Card Liability`
- `4010 Sales - Coffee & Tea`
- `4020 Sales - Food`
- `5040 Square Transaction Fees`
- `2200 Sales Tax Payable`

### Step 3: Upload Journal Entries

1. Go to the **Sales Processing** tab
2. Select a date range and load sales data
3. Click **"Generate Preview"** to create journal entries
4. Review the entries in the preview
5. In the Export section, you'll now see two options:
   - **"Upload to QuickBooks"** (primary button)
   - **"Download QuickBooks CSV"** (secondary option)
6. Click **"Upload to QuickBooks"**
7. The system will upload all balanced entries
8. You'll see a success message with the number of entries uploaded

### Step 4: Verify in QuickBooks

1. Log in to your QuickBooks Sandbox account
2. Go to **Banking → Make Deposits** or **Company → Journal Entries**
3. Verify that the journal entries were created correctly
4. Check the dates, amounts, and account mappings

## Production Setup

Once testing is complete in sandbox:

### 1. Get Production Credentials

1. Return to the QuickBooks Developer Portal
2. Switch to **Production** keys in your app
3. Copy the production Client ID and Client Secret
4. Update the redirect URI if needed (for production domain)

### 2. Update Environment Variables

```bash
QUICKBOOKS_ENVIRONMENT=production
QUICKBOOKS_CLIENT_ID=production_client_id_here
QUICKBOOKS_CLIENT_SECRET=production_client_secret_here
```

### 3. Reconnect with Production Account

1. Disconnect from sandbox in the Settings tab
2. Click "Connect to QuickBooks" again
3. This time, sign in with your **production** QuickBooks account
4. Re-map accounts if needed
5. Test with a small batch first

## Features

### OAuth 2.0 Authentication
- Secure token-based authentication
- Automatic token refresh when expired
- Revoke access from Settings tab

### Account Mapping
- **Auto-mapping**: System automatically matches accounts by name
- **Manual override**: Adjust any mappings using dropdown selectors
- **Visual status**: See which accounts are mapped vs unmapped
- **Persistent storage**: Mappings are saved locally

### Journal Entry Upload
- **Validation**: Only balanced entries can be uploaded
- **Batch processing**: Upload multiple entries at once
- **Error handling**: Clear error messages if upload fails
- **Success tracking**: See how many entries were uploaded successfully
- **Fallback to CSV**: CSV download still available as backup

### Export Panel Enhancements
- Shows QuickBooks connection status
- Primary option: Upload to QuickBooks (when connected)
- Secondary option: Download CSV (always available)
- Upload progress indicator
- Success/failure notifications

## Troubleshooting

### Connection Issues

**"Failed to initiate OAuth"**
- Check that Client ID and Secret are correct in `.env`
- Verify redirect URI matches the one in Intuit Developer Portal
- Restart the backend server after changing `.env`

**"QuickBooks not connected"**
- Click "Connect to QuickBooks" in Settings tab
- Complete the OAuth flow
- Check browser console for errors

### Upload Issues

**"Unmapped accounts"**
- Go to Settings → Account Mapping Panel
- Ensure all accounts in the list are mapped
- Save the mapping before uploading

**"Entry is not balanced"**
- Review the journal entry in the preview
- Check for rounding errors or missing lines
- Fix the underlying sales data or variance

**"Failed to upload"**
- Check QuickBooks connection status
- Verify token hasn't expired (auto-refreshes)
- Check for API errors in browser console

### Token Expiration

Tokens automatically refresh when:
- Loading connection status
- Uploading journal entries
- Fetching Chart of Accounts

If auto-refresh fails:
1. Go to Settings tab
2. Click "Disconnect"
3. Reconnect by clicking "Connect to QuickBooks"

## File Structure

### Backend Files
- `backend/quickbooks_auth.py` - OAuth 2.0 authentication service
- `backend/quickbooks_client.py` - QuickBooks API client
- `backend/quickbooks_service.py` - Business logic for uploads
- `backend/routes.py` - API endpoints (added QB routes)
- `backend/.env` - Configuration (add QB credentials)

### Frontend Files
- `frontend/src/components/QuickBooksConnect.jsx` - Connection UI
- `frontend/src/components/AccountMappingPanel.jsx` - Mapping editor
- `frontend/src/components/ExportPanel.jsx` - Enhanced export with QB upload
- `frontend/src/services/api.js` - API client (added QB methods)
- `frontend/src/App.jsx` - Added Settings tab

## Security Notes

- OAuth tokens are stored locally in `backend/data/settings.json`
- Tokens are never exposed to the frontend
- All API calls go through the backend proxy
- Refresh tokens allow long-term access without re-authentication
- Revoke access anytime from Settings tab

## Support

For issues with:
- QuickBooks API: https://help.developer.intuit.com/
- OAuth setup: https://developer.intuit.com/app/developer/qbo/docs/develop/authentication-and-authorization
- Developer portal: https://developer.intuit.com/app/developer/dashboard

## Next Steps

1. Test thoroughly in sandbox environment
2. Verify all journal entries upload correctly
3. Check account mappings match your QB setup
4. When ready, switch to production credentials
5. Run first production batch with small date range
6. Monitor for any errors or issues
