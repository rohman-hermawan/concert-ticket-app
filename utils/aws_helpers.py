import boto3
import uuid
import re
import os
import json
from decimal import Decimal

try:
    from werkzeug.security import generate_password_hash, check_password_hash
except ImportError:
    def generate_password_hash(password):
        return password
    def check_password_hash(hashed, password):
        return hashed == password

# --- BACKUP SETUP ---
BACKUP_DIR = 'local_backup'
S3_BACKUP_DIR = os.path.join(BACKUP_DIR, 's3')
DDB_BACKUP_FILE = os.path.join(BACKUP_DIR, 'dynamodb.json')

os.makedirs(S3_BACKUP_DIR, exist_ok=True)

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            if obj % 1 == 0:
                return int(obj)
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

s3 = boto3.client(
    's3',
    endpoint_url='http://localhost:4566',
    region_name='us-east-1',
    aws_access_key_id='test',
    aws_secret_access_key='test'
)
dynamodb = boto3.resource(
    'dynamodb',
    endpoint_url='http://localhost:4566',
    region_name='us-east-1',
    aws_access_key_id='test',
    aws_secret_access_key='test'
)

bucket_name = 'concert-photos'
table_name = 'Concerts'
tickets_table_name = 'Tickets'
users_table_name = 'Users'
promotions_table_name = 'Promotions'

# Global table variables
table = None
tickets_table = None
users_table = None
promotions_table = None

def init_tables_and_restore():
    global table, tickets_table, users_table, promotions_table
    is_restarted = False
    
    try:
        s3.head_bucket(Bucket=bucket_name)
    except Exception:
        s3.create_bucket(Bucket=bucket_name)
        is_restarted = True
        
    # Init Concerts
    try:
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[{'AttributeName': 'concert_id','KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'concert_id','AttributeType': 'S'}],
            BillingMode='PAY_PER_REQUEST'
        )
        table.meta.client.get_waiter('table_exists').wait(TableName=table_name)
        is_restarted = True
    except Exception:
        table = dynamodb.Table(table_name)

    # Init Tickets
    try:
        tickets_table = dynamodb.create_table(
            TableName=tickets_table_name,
            KeySchema=[{'AttributeName': 'ticket_id','KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'ticket_id','AttributeType': 'S'}],
            BillingMode='PAY_PER_REQUEST'
        )
        tickets_table.meta.client.get_waiter('table_exists').wait(TableName=tickets_table_name)
    except Exception:
        tickets_table = dynamodb.Table(tickets_table_name)

    # Init Users
    try:
        users_table = dynamodb.create_table(
            TableName=users_table_name,
            KeySchema=[{'AttributeName': 'email','KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'email','AttributeType': 'S'}],
            BillingMode='PAY_PER_REQUEST'
        )
        users_table.meta.client.get_waiter('table_exists').wait(TableName=users_table_name)
    except Exception:
        users_table = dynamodb.Table(users_table_name)

    # Init Promotions
    try:
        promotions_table = dynamodb.create_table(
            TableName=promotions_table_name,
            KeySchema=[{'AttributeName': 'promo_id','KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'promo_id','AttributeType': 'S'}],
            BillingMode='PAY_PER_REQUEST'
        )
        promotions_table.meta.client.get_waiter('table_exists').wait(TableName=promotions_table_name)
    except Exception:
        promotions_table = dynamodb.Table(promotions_table_name)

    # RESTORE DATA IF LOCALSTACK WAS RESTARTED
    if is_restarted:
        print("Restoring data from local backup...")
        if os.path.exists(S3_BACKUP_DIR):
            for filename in os.listdir(S3_BACKUP_DIR):
                filepath = os.path.join(S3_BACKUP_DIR, filename)
                if os.path.isfile(filepath):
                    with open(filepath, 'rb') as f:
                        s3.upload_fileobj(f, bucket_name, filename, ExtraArgs={'ACL': 'public-read'})
                        
        if os.path.exists(DDB_BACKUP_FILE):
            try:
                with open(DDB_BACKUP_FILE, 'r') as f:
                    data = json.load(f)
                for item in data.get(table_name, []):
                    table.put_item(Item=item)
                for item in data.get(tickets_table_name, []):
                    tickets_table.put_item(Item=item)
                for item in data.get(users_table_name, []):
                    users_table.put_item(Item=item)
                for item in data.get(promotions_table_name, []):
                    promotions_table.put_item(Item=item)
            except Exception as e:
                print("Restore failed:", e)

init_tables_and_restore()

def backup_ddb():
    try:
        data = {
            table_name: table.scan().get('Items', []),
            tickets_table_name: get_all_tickets(),
            users_table_name: users_table.scan().get('Items', []),
            promotions_table_name: promotions_table.scan().get('Items', [])
        }
        with open(DDB_BACKUP_FILE, 'w') as f:
            json.dump(data, f, cls=DecimalEncoder)
    except Exception as e:
        print("Backup failed:", e)

def register_user(email, password, name, whatsapp='', role='member'):
    response = users_table.get_item(Key={'email': email})
    if 'Item' in response:
        return False
    
    hashed_pw = generate_password_hash(password)
    users_table.put_item(Item={
        'user_id': str(uuid.uuid4()),
        'email': email,
        'password': hashed_pw,
        'name': name,
        'whatsapp': whatsapp,
        'role': role
    })
    backup_ddb()
    return True

def verify_login(email, password):
    response = users_table.get_item(Key={'email': email})
    user = response.get('Item')
    if user and check_password_hash(user['password'], password):
        return user
    return None

def get_user_by_email(email):
    response = users_table.get_item(Key={'email': email})
    return response.get('Item')

def update_user(email, name=None, whatsapp=None, avatar_url=None):
    user = get_user_by_email(email)
    if not user:
        return False
    if name is not None:
        user['name'] = name
    if whatsapp is not None:
        user['whatsapp'] = whatsapp
    if avatar_url is not None:
        user['avatar_url'] = avatar_url
    users_table.put_item(Item=user)
    backup_ddb()
    return True

def get_all_tickets():
    response = tickets_table.scan()
    return response.get('Items', [])

def get_tickets_by_email(email):
    items = get_all_tickets()
    return [item for item in items if item.get('email') == email]

def upload_photo(file, key):
    try:
        s3.head_bucket(Bucket=bucket_name)
    except Exception:
        s3.create_bucket(Bucket=bucket_name)
        
    # Save a local backup copy first
    file.seek(0)
    local_path = os.path.join(S3_BACKUP_DIR, key)
    file.save(local_path)
    
    # Upload from local backup copy to S3
    with open(local_path, 'rb') as f:
        # ExtraArgs={'ACL': 'public-read'} solves the empty/broken image issue!
        s3.upload_fileobj(f, bucket_name, key, ExtraArgs={'ACL': 'public-read'})
        
    return f"http://localhost:4566/{bucket_name}/{key}"

def add_concert(form_data, photo_url):
    table.put_item(Item={
        'concert_id': str(uuid.uuid4()),
        'title': form_data.get('title', ''),
        'date': form_data.get('date', ''), # Fallback
        'date_start': form_data.get('date_start', ''),
        'date_end': form_data.get('date_end', ''),
        'is_multi_day': form_data.get('is_multi_day') == 'true',
        'time': form_data.get('time', ''), # Fallback
        'time_start': form_data.get('time_start', ''),
        'time_end': form_data.get('time_end', ''),
        'location': form_data.get('location', ''),
        'description': form_data.get('description', ''),
        'price_type': form_data.get('price_type', 'both'),
        'price_regular': form_data.get('price_regular', '0'),
        'price_vip': form_data.get('price_vip', '0'),
        'photo_url': photo_url
    })
    backup_ddb()

def get_all_concerts(search_query=None):
    items = table.scan().get('Items', [])
    for item in items:
        item.setdefault('price_regular', '0')
        item.setdefault('price_vip', '0')
        item.setdefault('location', 'TBA')
        item.setdefault('time', 'TBA')
        item.setdefault('description', '')
        
    if search_query:
        query_lower = search_query.lower()
        filtered = []
        for item in items:
            if query_lower in item.get('title', '').lower() or query_lower in item.get('location', '').lower():
                filtered.append(item)
        return filtered
    return items

def get_concert(concert_id):
    response = table.get_item(Key={'concert_id': concert_id})
    item = response.get('Item')
    if item:
        item.setdefault('price_regular', '0')
        item.setdefault('price_vip', '0')
        item.setdefault('location', 'TBA')
        item.setdefault('time', 'TBA')
        item.setdefault('description', '')
    return item

def delete_concert(concert_id):
    table.delete_item(Key={'concert_id': concert_id})
    backup_ddb()

def update_concert(concert_id, form_data, photo_url=None):
    concert = get_concert(concert_id)
    if not concert:
        return
    
    concert['title'] = form_data['title']
    concert['date_start'] = form_data.get('date_start', '')
    concert['date_end'] = form_data.get('date_end', '')
    concert['is_multi_day'] = form_data.get('is_multi_day') == 'true'
    concert['time_start'] = form_data.get('time_start', '')
    concert['time_end'] = form_data.get('time_end', '')
    concert['date'] = form_data.get('date_start', '') # Fallback compatibility
    concert['time'] = form_data.get('time_start', '') # Fallback compatibility
    concert['location'] = form_data.get('location', 'TBA')
    concert['description'] = form_data.get('description', '')
    concert['price_type'] = form_data.get('price_type', 'both')
    concert['price_regular'] = form_data.get('price_regular', 0)
    concert['price_vip'] = form_data.get('price_vip', 0)
    
    if photo_url:
        concert['photo_url'] = photo_url
        
    table.put_item(Item=concert)
    backup_ddb()

def book_ticket(concert_id, form_data):
    ticket_id = f"TIX-{str(uuid.uuid4())[:8].upper()}"
    
    qty = int(form_data.get('qty', 1))
    ticket_type = form_data.get('ticket_type', 'Regular')
    
    concert = get_concert(concert_id)
    if not concert:
        return None
        
    unit_price = int(float(concert.get('price_vip', 0))) if ticket_type == 'VIP' else int(float(concert.get('price_regular', 0)))
    total_price = unit_price * qty
    
    tickets_table.put_item(Item={
        'ticket_id': ticket_id,
        'concert_id': concert_id,
        'name': form_data.get('name', ''),
        'email': form_data.get('email', ''),
        'qty': qty,
        'ticket_type': ticket_type,
        'total_price': total_price,
        'status': 'pending_payment',
        'created_at': str(uuid.uuid4()) # Not really a timestamp but unique enough for this demo, better use real time later
    })
    backup_ddb()
    return ticket_id

def get_ticket(ticket_id):
    response = tickets_table.get_item(Key={'ticket_id': ticket_id})
    return response.get('Item')

def update_ticket_status(ticket_id, new_status):
    ticket = get_ticket(ticket_id)
    if not ticket:
        return False
    ticket['status'] = new_status
    tickets_table.put_item(Item=ticket)
    backup_ddb()
    return True

def validate_ticket(ticket_id, admin_email):
    """
    Validates a ticket atomically using DynamoDB conditional update.
    Returns (success, message)
    """
    import datetime
    now = datetime.datetime.now().isoformat()
    
    try:
        tickets_table.update_item(
            Key={'ticket_id': ticket_id},
            UpdateExpression="SET #s = :used, validated_at = :at, validated_by = :by",
            ConditionExpression="#s = :active",
            ExpressionAttributeNames={'#s': 'status'},
            ExpressionAttributeValues={
                ':used': 'used',
                ':at': now,
                ':by': admin_email,
                ':active': 'active'
            }
        )
        backup_ddb()
        return True, "Tiket berhasil divalidasi."
    except dynamodb.meta.client.exceptions.ConditionalCheckFailedException:
        ticket = get_ticket(ticket_id)
        if not ticket:
            return False, "Tiket tidak ditemukan."
        if ticket.get('status') == 'used':
            return False, f"Tiket sudah digunakan pada {ticket.get('validated_at')}."
        return False, f"Status tiket tidak valid untuk divalidasi ({ticket.get('status')})."
    except Exception as e:
        return False, str(e)

def add_promotion(title, image_url):
    promo_id = str(uuid.uuid4())
    promotions_table.put_item(Item={
        'promo_id': promo_id,
        'title': title,
        'image_url': image_url
    })
    backup_ddb()
    return promo_id

def get_all_promotions():
    response = promotions_table.scan()
    return response.get('Items', [])

def delete_promotion(promo_id):
    promotions_table.delete_item(Key={'promo_id': promo_id})
    backup_ddb()

def init_admin():
    try:
        register_user('admin@tixketz.com', 'admin123', 'Administrator', '', 'admin')
    except Exception:
        pass

init_admin()
