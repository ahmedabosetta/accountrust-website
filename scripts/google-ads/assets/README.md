# AccounTrust Google Ads creative assets

Generated via Higgsfield (`gpt_image_2_6`) for AccounTrust Search / Performance Max.

| File | Aspect | Notes |
|------|--------|-------|
| `accounting_desk_16x9.jpeg` | 16:9 source | Higgsfield original |
| `erp_dashboard_16x9.jpeg` | 16:9 source | Higgsfield original |
| `office_square_1x1.jpeg` | 1:1 | Uploaded to PMax as `SQUARE_MARKETING_IMAGE` |
| `collaboration_square_1x1.jpeg` | 1:1 | Uploaded to PMax as `SQUARE_MARKETING_IMAGE` |
| `accounting_desk_1p91.jpeg` | 1200×628 (1.91:1) | Cropped for PMax `MARKETING_IMAGE` |
| `erp_dashboard_1p91.jpeg` | 1200×628 (1.91:1) | Cropped for PMax `MARKETING_IMAGE` |

## API limits observed

- **Search RSA**: text-only; phone numbers in headlines are policy-prohibited (`PHONE_NUMBER_IN_AD_TEXT`). Use Call assets instead.
- **Search `AD_IMAGE`**: cannot be linked via `CampaignAsset` (`UNSUPPORTED_FIELD_TYPE`) in this API surface — keep files ready for UI / Display / Demand Gen.
- **PMax**: square and 1.91:1 marketing images can be linked to the asset group.

Upload helper: `python upload_image_assets.py`
