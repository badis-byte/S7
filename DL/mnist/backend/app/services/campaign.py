"""Single-row campaign controls (spec PART 12.5).

Keeping this in the database lets administrators open/close participation and
toggle the leaderboard without redeploying. Environment variables act as a
hard upper bound (``LEADERBOARD_ENABLED=false`` disables it regardless).
"""

from __future__ import annotations

from sqlalchemy.orm import Session as DbSession

from app.db.models import CampaignSetting

_SETTINGS_ID = 1


def get_campaign_settings(db: DbSession) -> CampaignSetting:
    row = db.get(CampaignSetting, _SETTINGS_ID)
    if row is None:
        row = CampaignSetting(id=_SETTINGS_ID)
        db.add(row)
        db.commit()
        db.refresh(row)
    return row
