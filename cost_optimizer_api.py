import boto3
import json
from decimal import Decimal
from datetime import datetime

def decimal_to_float(obj):
    """DynamoDB returns Decimal type — convert to float for JSON"""
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError(f"Object {obj} is not JSON serializable")

def make_response(status, data, headers=None):
    """Helper to build a proper API Gateway response"""
    base_headers = {
        'Content-Type': 'application/json',
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET,OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type'
    }
    if headers:
        base_headers.update(headers)
    return {
        'statusCode': status,
        'headers': base_headers,
        'body': json.dumps(data, default=decimal_to_float)
    }

def lambda_handler(event, context):
    """
    DASHBOARD API
    GET /metrics  → Returns EC2 status + total savings count
    GET /history  → Returns last 20 optimization actions from DynamoDB
    """

    # Handle CORS preflight request
    if event.get('httpMethod') == 'OPTIONS':
        return make_response(200, {})

    path = event.get('path', '/metrics')

    try:
        dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')
        ec2 = boto3.client('ec2', region_name='ap-south-1')
        table = dynamodb.Table('cost-optimizer-logs')

        # HISTORY endpoint
        if '/history' in path:
            scan_result = table.scan()
            items = scan_result.get('Items', [])
            items.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            return make_response(200, items[:20])

        # METRICS endpoint (default)
        else:
            ec2_result = ec2.describe_instances()

            running_count = 0
            stopped_count = 0
            instances_list = []

            for reservation in ec2_result['Reservations']:
                for instance in reservation['Instances']:
                    state = instance['State']['Name']
                    tags = {t['Key']: t['Value'] for t in instance.get('Tags', [])}
                    name = tags.get('Name', 'Unnamed')
                    inst_type = instance['InstanceType']

                    if state in ['running', 'stopped', 'stopping', 'pending']:
                        if state == 'running':
                            running_count += 1
                        elif state == 'stopped':
                            stopped_count += 1

                        instances_list.append({
                            'id': instance['InstanceId'],
                            'name': name,
                            'type': inst_type,
                            'state': state,
                            'launch_time': str(instance.get('LaunchTime', ''))
                        })

            log_scan = table.scan()
            log_items = log_scan.get('Items', [])

            total_savings = sum(
                float(item.get('estimated_hourly_savings', 0))
                for item in log_items
            )

            return make_response(200, {
                'running_instances': running_count,
                'stopped_instances': stopped_count,
                'total_optimizations': len(log_items),
                'total_savings_usd': round(total_savings, 4),
                'instances': instances_list,
                'last_updated': datetime.utcnow().isoformat()
            })

    except Exception as e:
        print(f"Error: {str(e)}")
        return make_response(500, {'error': str(e)})