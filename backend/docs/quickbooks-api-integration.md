# QuickBooks API Integration Plan

**Status:** Planned (Not Implemented)
**Date:** 2026-01-20
**Purpose:** Direct upload of journal entries to QuickBooks Online via API

---

## Overview

This document outlines the plan to integrate direct QuickBooks API uploads as an alternative to the current CSV export workflow. This would eliminate the manual import step and provide real-time validation.

## Current Workflow

1. User generates journal entries in the app
2. User downloads CSV file
3. User manually imports CSV into QuickBooks

## Proposed Workflow

1. User generates journal entries in the app
2. User clicks "Upload to QuickBooks"
3. Entries are automatically created in QuickBooks via API

---

## QuickBooks API Capabilities

### JournalEntry Endpoint

**Documentation:** https://developer.intuit.com/app/developer/qbo/docs/api/accounting/all-entities/journalentry

**Key Requirements:**
- Each entry must have at least one debit and one credit line
- Debits must equal credits (balanced)
- Each line references an account by ID (not name)
- Supports descriptions, dates, document numbers

### Example JSON Structure

```json
{
  "TxnDate": "2026-01-15",
  "DocNumber": "JE46027",
  "Line": [
    {
      "Description": "Cash sales - Central",
      "Amount": 1500.00,
      "DetailType": "JournalEntryLineDetail",
      "JournalEntryLineDetail": {
        "PostingType": "Debit",
        "AccountRef": {
          "value": "35",
          "name": "Cash"
        }
      }
    },
    {
      "Description": "Sales revenue - Central",
      "Amount": 1500.00,
      "DetailType": "JournalEntryLineDetail",
      "JournalEntryLineDetail": {
        "PostingType": "Credit",
        "AccountRef": {
          "value": "79",
          "name": "Sales"
        }
      }
    }
  ]
}
```

---

## Authentication Setup

### OAuth 2.0 Requirements

QuickBooks uses OAuth 2.0 for all API access. You'll need:

1. **Intuit Developer Account**
   - Sign up at: https://developer.intuit.com
   - Free for development/sandbox use

2. **Create OAuth App**
   - Platform: "QuickBooks Online and Payments"
   - Get Client ID and Client Secret from Keys & OAuth tab

3. **OAuth Endpoints**
   - Authorization URL: `https://appcenter.intuit.com/connect/oauth2`
   - Token URL: `https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer`
   - Production Base: `https://quickbooks.api.intuit.com`
   - Sandbox Base: `https://sandbox-quickbooks.api.intuit.com`

4. **Redirect URI**
   - Configure in your app settings
   - Example: `http://localhost:5001/callback/quickbooks`

5. **Token Management**
   - Access tokens expire after 1 hour
   - Refresh tokens expire after 6 months
   - Must implement automatic token refresh

### OAuth Flow

```
1. User clicks "Connect to QuickBooks"
2. Redirect to Intuit authorization page
3. User logs in and approves access
4. Intuit redirects back with authorization code
5. Exchange code for access token and refresh token
6. Store tokens securely (encrypted)
7. Use access token for API calls
8. Refresh token before expiration
```

---

## Python Implementation

### Required Libraries

```bash
pip install python-quickbooks
pip install intuitlib
```

### Basic Setup Code

```python
from intuitlib.client import AuthClient
from quickbooks import QuickBooks
from quickbooks.objects.journalentry import (
    JournalEntry,
    JournalEntryLine,
    JournalEntryLineDetail
)
from quickbooks.objects.account import Account

# Initialize OAuth client
auth_client = AuthClient(
    client_id='YOUR_CLIENT_ID',
    client_secret='YOUR_CLIENT_SECRET',
    access_token='ACCESS_TOKEN',
    environment='sandbox',  # or 'production'
    redirect_uri='http://localhost:5001/callback/quickbooks',
)

# Initialize QuickBooks client
qb_client = QuickBooks(
    auth_client=auth_client,
    refresh_token='REFRESH_TOKEN',
    company_id='COMPANY_ID',
)
```

### Creating a Journal Entry

```python
def create_journal_entry(qb_client, entry_data):
    """
    Create a journal entry in QuickBooks.

    Args:
        qb_client: Authenticated QuickBooks client
        entry_data: Dict with date, doc_number, and lines

    Returns:
        Created JournalEntry object
    """
    journal_entry = JournalEntry()
    journal_entry.TxnDate = entry_data['date']
    journal_entry.DocNumber = entry_data['doc_number']

    lines = []
    for line_data in entry_data['lines']:
        line = JournalEntryLine()
        line.Description = line_data['description']
        line.Amount = line_data['amount']
        line.DetailType = "JournalEntryLineDetail"

        detail = JournalEntryLineDetail()
        detail.PostingType = line_data['posting_type']  # 'Debit' or 'Credit'
        detail.AccountRef = {
            'value': line_data['account_id']
        }

        line.JournalEntryLineDetail = detail
        lines.append(line)

    journal_entry.Line = lines
    journal_entry.save(qb=qb_client)

    return journal_entry
```

### Account Mapping

```python
def get_account_mapping(qb_client):
    """
    Fetch all accounts from QuickBooks and create name -> ID mapping.

    Returns:
        Dict mapping account names to account IDs
    """
    accounts = Account.all(qb=qb_client)
    mapping = {}

    for account in accounts:
        mapping[account.Name] = account.Id

    return mapping
```

---

## Implementation Steps

### Phase 1: Authentication (1-2 days)

1. **Create OAuth App**
   - Register app in Intuit Developer Portal
   - Get Client ID and Client Secret
   - Configure redirect URIs

2. **Add OAuth Routes**
   - `GET /api/quickbooks/connect` - Initiate OAuth flow
   - `GET /api/callback/quickbooks` - Handle OAuth callback
   - `POST /api/quickbooks/disconnect` - Revoke tokens

3. **Token Storage**
   - Add `quickbooks_tokens` table to local storage
   - Store: access_token, refresh_token, expiry, company_id
   - Encrypt tokens at rest

4. **Token Refresh Logic**
   - Check token expiry before each API call
   - Auto-refresh if expired
   - Handle refresh failures gracefully

### Phase 2: Account Mapping (1 day)

1. **Fetch QuickBooks Accounts**
   - Query all accounts via API
   - Cache locally for performance
   - Refresh daily or on-demand

2. **Map Local Names to QB IDs**
   - Create mapping table: local_account_name -> quickbooks_account_id
   - Allow user to configure mappings via UI
   - Store mappings in local storage

3. **Account Validation**
   - Verify all accounts exist before upload
   - Warn user if unmapped accounts found

### Phase 3: Journal Entry Upload (1-2 days)

1. **Transform Format**
   - Convert internal journal entry format to QuickBooks format
   - Apply account ID mappings
   - Validate debits = credits

2. **Create Upload Route**
   - `POST /api/quickbooks/upload-entries`
   - Accept journal entries array
   - Return success/failure for each entry

3. **Batch Upload Logic**
   - Upload entries sequentially (avoid rate limits)
   - Track success/failure for each entry
   - Provide detailed error messages

4. **Error Handling**
   - Network errors: Retry with exponential backoff
   - Validation errors: Report to user
   - Token errors: Re-authenticate

### Phase 4: Frontend Integration (1 day)

1. **Add QuickBooks Connection UI**
   - "Connect to QuickBooks" button
   - Show connection status
   - Display connected company name

2. **Account Mapping UI**
   - Show local accounts vs QB accounts
   - Allow drag-drop or dropdown mapping
   - Highlight unmapped accounts

3. **Upload Button**
   - Add "Upload to QuickBooks" button to Export panel
   - Show upload progress
   - Display success/error results

---

## Data Flow

### Current Flow
```
Square API → Sales Data
Google Sheets → Variance & Paid Outs
Transform Service → Journal Entries
Export Service → CSV File
User → Manual Import to QuickBooks
```

### Proposed Flow
```
Square API → Sales Data
Google Sheets → Variance & Paid Outs
Transform Service → Journal Entries
QuickBooks Service → Direct Upload
QuickBooks API → Journal Entries Created
```

---

## Benefits

### Automation
- Eliminates manual CSV import step
- Reduces human error
- Saves time (2-5 minutes per export)

### Validation
- Real-time validation of account references
- Immediate error feedback
- Can't import malformed entries

### Integration
- Entries appear in QuickBooks instantly
- No file management required
- Can update existing entries if needed

### Audit Trail
- Track which entries were uploaded when
- Log API responses for troubleshooting
- Can implement approval workflow

---

## Challenges & Considerations

### OAuth Complexity
- Requires secure token storage
- Token refresh logic needed
- User must grant permissions

### Account ID Mapping
- QuickBooks uses IDs, not names
- Must maintain mapping table
- Accounts may be renamed in QuickBooks

### Rate Limits
- QuickBooks API has rate limits (500 requests/minute)
- Must implement throttling for large batches
- Consider queueing for very large uploads

### Error Recovery
- Network failures during upload
- Partial success scenarios
- Must track which entries succeeded

### User Experience
- OAuth flow can be confusing for non-technical users
- Need clear instructions
- Fallback to CSV if API fails

---

## Cost Considerations

### QuickBooks API Access
- **Free Tier:** Sandbox access for testing
- **Production:** Requires QuickBooks Online subscription (user already has this)
- **API Limits:** 500 requests/minute (sufficient for typical usage)

### Development Time
- Estimated: 4-6 days of development
- Additional: Testing and refinement

---

## Alternative: Hybrid Approach

Keep CSV export as primary method, add QuickBooks API as optional enhancement:

**Benefits:**
- User can choose workflow
- Fallback if API has issues
- Gradual rollout

**Implementation:**
- Add "Upload to QuickBooks" button next to "Download CSV"
- Show both options in Export panel
- Track usage to see which is preferred

---

## Security Considerations

1. **Token Storage**
   - Encrypt tokens at rest
   - Use environment variables for OAuth credentials
   - Never log tokens

2. **Scope Limitation**
   - Request minimal OAuth scopes needed
   - Only request `com.intuit.quickbooks.accounting` scope

3. **User Consent**
   - Clear explanation of what app will do
   - Allow user to disconnect at any time
   - Don't auto-connect without permission

---

## Testing Strategy

### Sandbox Testing
1. Create QuickBooks Online Sandbox account (free)
2. Test OAuth flow end-to-end
3. Test journal entry creation
4. Test error scenarios

### Production Testing
1. Start with test company
2. Upload sample entries
3. Verify in QuickBooks
4. Compare with CSV import results

---

## Resources

### Documentation
- [QuickBooks JournalEntry API](https://developer.intuit.com/app/developer/qbo/docs/api/accounting/all-entities/journalentry)
- [QuickBooks OAuth 2.0 Setup](https://developer.intuit.com/app/developer/qbo/docs/develop/authentication-and-authorization/oauth-2.0)
- [QuickBooks API Reference](https://developer.intuit.com/app/developer/qbo/docs/learn/explore-the-quickbooks-online-api)

### Python Libraries
- [python-quickbooks](https://pypi.org/project/python-quickbooks/)
- [python-quickbooks GitHub](https://github.com/ej2/python-quickbooks)
- [intuitlib (OAuth)](https://pypi.org/project/intuitlib/)

### Community Resources
- [QuickBooks Developer Forum](https://help.developer.intuit.com/s/)
- [Stack Overflow - QuickBooks API](https://stackoverflow.com/questions/tagged/quickbooks-online-api)

---

## Decision Log

### 2026-01-20: Plan Created
- Researched QuickBooks API capabilities
- Documented implementation approach
- Estimated effort: 4-6 days
- **Decision:** Not implementing immediately, keeping plan for future

---

## Next Steps (When Ready to Implement)

1. Create Intuit Developer account
2. Create sandbox app for testing
3. Implement OAuth flow in backend
4. Test authentication with sandbox
5. Implement account mapping
6. Implement journal entry upload
7. Test with sample data
8. Add frontend UI
9. User acceptance testing
10. Deploy to production
