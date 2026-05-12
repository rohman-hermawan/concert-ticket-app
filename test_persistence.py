import boto3

dynamodb = boto3.resource('dynamodb', endpoint_url='http://localhost:4566', region_name='us-east-1')

def test_persistence():
    try:
        table = dynamodb.create_table(
            TableName='TestTable',
            KeySchema=[{'AttributeName': 'id', 'KeyType': 'HASH'}],
            AttributeDefinitions=[{'AttributeName': 'id', 'AttributeType': 'S'}],
            BillingMode='PAY_PER_REQUEST'
        )
        table.meta.client.get_waiter('table_exists').wait(TableName='TestTable')
        print("Table created.")
    except Exception as e:
        print("Table already exists or error:", e)
        table = dynamodb.Table('TestTable')

    table.put_item(Item={'id': 'test1', 'value': 'hello'})
    print("Item added.")
    
    response = table.get_item(Key={'id': 'test1'})
    print("Item retrieved:", response.get('Item'))

test_persistence()
