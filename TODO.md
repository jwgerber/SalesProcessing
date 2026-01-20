# TODO - Next Session

## Issues to Fix

### 1. QuickBooks Chart of Accounts Not Pulling All Accounts
**Problem:** The QuickBooks account sync is only showing expense accounts, not all account types.

**Investigation needed:**
- Check `quickbooks_client.py` → `get_chart_of_accounts()` method
- The query might be filtering to only expense accounts
- Should pull all account types: Assets, Liabilities, Equity, Revenue, Expenses

**File to check:**
- `backend/quickbooks_client.py` lines 38-62

**Current code:**
```python
def get_chart_of_accounts(self) -> List[Dict]:
    accounts = Account.all(qb=self.client)
    return [
        {
            'id': str(account.Id),
            'name': account.Name,
            'type': account.AccountType,
            'sub_type': account.AccountSubType or '',
            'active': account.Active,
            'fully_qualified_name': account.FullyQualifiedName or account.Name,
        }
        for account in accounts
        if account.Active  # Only include active accounts
    ]
```

**Possible fix:** The filter `if account.Active` is correct, but might need to check if the query itself is limited. Test in sandbox to see all account types returned.

---

## Features to Add

### 2. QuickBooks Sync Button for Sales Journal Entries
**Location:** Export panel (Sales Processing tab)

**Requirements:**
- Add button next to existing "Upload to QuickBooks" button
- Button should say "Sync to QuickBooks" or similar
- Should initiate the full upload process
- Show progress/status feedback
- Handle errors gracefully

**Files to modify:**
- `frontend/src/components/ExportPanel.jsx` (already has upload functionality)
- May just need to rename/reorganize existing button

**Note:** The "Upload to QuickBooks" button already exists - user might want a different workflow or naming convention. Clarify if they want:
- A separate sync vs upload button?
- Or just better labeling of existing functionality?

---

### 3. QuickBooks Sync Button for Deposits
**Location:** Deposit Tracker tab

**Requirements:**
- Add ability to upload deposits directly to QuickBooks
- Similar to journal entry upload workflow
- Need to create deposit objects in QuickBooks (different from journal entries)
- Button in DepositTracker component

**Files to create/modify:**
- `frontend/src/components/DepositTracker.jsx` - Add sync button
- `backend/quickbooks_client.py` - Add `create_deposit()` method
- `backend/quickbooks_service.py` - Add `upload_deposits()` method
- `backend/routes.py` - Add `/api/quickbooks/upload-deposits` endpoint

**Implementation approach:**
1. Use QuickBooks `Deposit` object (not JournalEntry)
2. Map Square transfer details to QB deposit format
3. Handle multiple deposits in batch
4. Show success/failure for each deposit

---

## Session Summary

**What was completed:**
- ✅ Full QuickBooks OAuth 2.0 integration
- ✅ Account mapping panel with auto-mapping
- ✅ Journal entry upload to QuickBooks
- ✅ Settings tab for QB configuration
- ✅ Startup/stop scripts (`./start.sh` and `./stop.sh`)
- ✅ Fixed OAuth state parameter handling
- ✅ Fixed AuthClient initialization
- ✅ Added LocalStorage class wrapper

**Current status:**
- QuickBooks connection works
- OAuth flow successful
- Account mapping panel loads but showing limited accounts
- Journal entry upload functionality is ready (once account mapping is complete)

**Branch:** `feature/quickbooks-integration`

**To test:**
1. Run `./start.sh`
2. Go to Settings tab
3. Connect to QuickBooks
4. Check Account Mapping panel - should show all account types, not just expenses
