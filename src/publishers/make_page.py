import re
import requests
from config import settings

def send(image_url,caption):
    url=settings.MAKE_FACEBOOK_WEBHOOK
    if not re.fullmatch(r'https://hook\.[a-z0-9-]+\.make\.com/[a-zA-Z0-9_-]+',url):
        raise ValueError("Invalid Make webhook")
    key=image_url.split('/')[-1].split('.')[0]
    response=requests.post(url,json={'page_id':settings.FB_PAGE_ID,'caption':caption,
        'image_url':image_url,'event_id':key},timeout=45,allow_redirects=False)
    if response.status_code in (400,401,403,404,410,429):
        return {'error':f'Make rejected request ({response.status_code})'}
    response.raise_for_status()
    # Make's default "Accepted" response does not prove publication.
    result=response.json()
    post=str(result.get('post_id',''))
    if str(result.get('page_id'))!=settings.FB_PAGE_ID or not re.fullmatch(r'(?:1489142650957075_)?[0-9]+',post):
        raise RuntimeError('Facebook delivery unconfirmed')
    return {'id':post,'status':'published'}
