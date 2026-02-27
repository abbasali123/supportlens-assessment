# Sample Pull Request

## Title
Add free-text search for trace list and highlight matching content

## Summary
This PR improves observability workflows by allowing operators to quickly locate traces using keywords from user messages or bot responses.

## Changes
- Added client-side search input above trace table
- Added case-insensitive filtering across `user_message` and `bot_response`
- Added lightweight highlight style for matched substrings
- Updated empty state text for search + category combinations

## Why
Category filtering alone is not enough during incident triage. Search significantly improves speed when looking for specific issues (for example, "MFA" or "invoice").

## Testing
- Verified search works with category filter enabled and disabled
- Verified row expansion still works after filtering
- Verified no regression in chat submission and analytics refresh
