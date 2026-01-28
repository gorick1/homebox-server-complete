"""Autoprint API routes."""

import httpx
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from loguru import logger

from homebox_companion import HomeboxClient

from ..dependencies import get_client, get_token

router = APIRouter()


async def trigger_autoprint(
    token: str,
    item_id: str,
    item_type: str,  # 'item' or 'location'
    client: HomeboxClient,
) -> None:
    """Trigger autoprint for a newly created item or location.
    
    Currently, this just logs the autoprint request. The actual rendering
    and printing is handled by the label-designer frontend, which can
    detect new items via Homebox API polling and trigger printing when
    autoprint is enabled.
    
    Args:
        token: Authentication token
        client: Homebox client
        item_id: ID of the created item or location
        item_type: 'item' or 'location' - determines which default template to use
    """
    try:
        logger.debug(f"Autoprint requested for {item_type} {item_id}")
        
        # Get item/location details from Homebox for logging
        if item_type == "item":
            item_data = await client.get_item(token, item_id)
        elif item_type == "location":
            item_data = await client.get_location(token, item_id)
        else:
            logger.error(f"Invalid item type: {item_type}")
            return
        
        item_name = item_data.get("name", "Unknown")
        logger.info(f"Autoprint ready for {item_type}: {item_name} (ID: {item_id})")
        
        # The label-designer frontend can detect this via Homebox API polling
        # and automatically print when autoprint is enabled and a default
        # template is set for this item type.
        
    except Exception as e:
        logger.error(f"Error in autoprint trigger for {item_type} {item_id}: {e}")


@router.post("/autoprint/trigger")
async def trigger_autoprint_route(
    item_id: str,
    type: str,
    token: Annotated[str, Depends(get_token)],
    client: Annotated[HomeboxClient, Depends(get_client)],
) -> dict[str, Any]:
    """HTTP endpoint to trigger autoprint.
    
    This endpoint can be called from the label-designer frontend when a user
    manually requests autoprint for an item or location.
    """
    await trigger_autoprint(token=token, item_id=item_id, item_type=type, client=client)
    return {"ok": True, "message": f"Autoprint triggered for {type} {item_id}"}

