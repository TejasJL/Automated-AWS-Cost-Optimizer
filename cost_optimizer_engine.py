import boto3
import json
from datetime import datetime, timedelta
import os
import uuid

def lambda_handler(event, context):
    """
    COST OPTIMIZER ENGINE
    - Gets all running EC2 instances
    - Checks CPU from CloudWatch (last 30 min)
    - Stops any instance with CPU < 5% (idle)
    - Logs to DynamoDB
    - Sends SNS email alert
    """

    # Connect to AWS services in Mumbai region
    ec2 = boto3.client('ec2', region_name='ap-south-1')
    cloudwatch = boto3.client('cloudwatch', region_name='ap-south-1')
    dynamodb = boto3.resource('dynamodb', region_name='ap-south-1')
    sns = boto3.client('sns', region_name='ap-south-1')

    table = dynamodb.Table('cost-optimizer-logs')

    print("=" * 50)
    print(f"Cost Optimizer started at {datetime.utcnow()}")

    # STEP 1: Find all RUNNING EC2 instances
    response = ec2.describe_instances(
        Filters=[{'Name': 'instance-state-name', 'Values': ['running']}]
    )

    stopped_instances = []
    checked_count = 0

    for reservation in response['Reservations']:
        for instance in reservation['Instances']:
            instance_id = instance['InstanceId']
            instance_type = instance['InstanceType']

            # Get the Name tag
            tags = {tag['Key']: tag['Value'] for tag in instance.get('Tags', [])}
            instance_name = tags.get('Name', 'Unnamed')

            # PROTECTION: Skip instances tagged with keep-running
            if tags.get('cost-optimizer') == 'keep-running':
                print(f"Skipping {instance_id} - protected tag found")
                continue

            checked_count += 1
            print(f"Checking: {instance_name} ({instance_id}) [{instance_type}]")

            # STEP 2: Get average CPU for last 30 minutes from CloudWatch
            try:
                cpu_data = cloudwatch.get_metric_statistics(
                    Namespace='AWS/EC2',
                    MetricName='CPUUtilization',
                    Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
                    StartTime=datetime.utcnow() - timedelta(minutes=30),
                    EndTime=datetime.utcnow(),
                    Period=1800,
                    Statistics=['Average']
                )

                # If no data yet (instance just started), skip it
                if not cpu_data['Datapoints']:
                    print(f"   No CPU data yet for {instance_id}, skipping")
                    continue

                avg_cpu = cpu_data['Datapoints'][0]['Average']
                print(f"   Average CPU: {avg_cpu:.2f}%")

                # STEP 3: If CPU < 5% → instance is IDLE → STOP IT
                if avg_cpu < 5.0:
                    print(f"   CPU below 5%! STOPPING instance {instance_id}")

                    ec2.stop_instances(InstanceIds=[instance_id])

                    hourly_cost = get_hourly_cost(instance_type)

                    # STEP 4: Log this action to DynamoDB
                    log_item = {
                        'id': str(uuid.uuid4()),
                        'instance_id': instance_id,
                        'instance_name': instance_name,
                        'instance_type': instance_type,
                        'action': 'STOPPED',
                        'cpu_utilization': str(round(avg_cpu, 2)),
                        'estimated_hourly_savings': str(hourly_cost),
                        'timestamp': datetime.utcnow().isoformat(),
                        'reason': f'CPU {avg_cpu:.2f}% was below 5% threshold'
                    }

                    table.put_item(Item=log_item)
                    print(f"   Logged to DynamoDB")

                    stopped_instances.append({
                        'instance_id': instance_id,
                        'instance_name': instance_name,
                        'instance_type': instance_type,
                        'cpu': avg_cpu,
                        'savings': hourly_cost
                    })

                else:
                    print(f"   Instance is active (CPU {avg_cpu:.2f}%), keeping it running")

            except Exception as e:
                print(f"   Error checking {instance_id}: {str(e)}")
                continue

    # STEP 5: If any instances were stopped, send email via SNS
    if stopped_instances:
        total_savings = sum(inst['savings'] for inst in stopped_instances)

        email_body = f"""
AWS COST OPTIMIZER — AUTO-STOP REPORT
==========================================

Instances Stopped This Run: {len(stopped_instances)}
Estimated Savings: ${total_savings:.4f} per hour

STOPPED INSTANCES:
"""
        for inst in stopped_instances:
            email_body += f"""
Instance Name : {inst['instance_name']}
  Instance ID   : {inst['instance_id']}
  Type          : {inst['instance_type']}
  CPU Usage     : {inst['cpu']:.2f}% (idle < 5%)
  Hourly Saving : ${inst['savings']}/hr
"""

        email_body += f"""
==========================================
Total Checked   : {checked_count} instances
Time            : {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}
Region          : ap-south-1 (Mumbai)

Your AWS Cost Optimizer is working!
"""

        sns_arn = os.environ.get('SNS_TOPIC_ARN', '')
        if sns_arn:
            sns.publish(
                TopicArn=sns_arn,
                Subject=f'Cost Optimizer: Auto-stopped {len(stopped_instances)} idle instance(s)',
                Message=email_body
            )
            print(f"Email sent via SNS")

    print(f"\nDone! Checked: {checked_count}, Stopped: {len(stopped_instances)}")
    print("=" * 50)

    return {
        'statusCode': 200,
        'body': json.dumps({
            'checked': checked_count,
            'stopped': len(stopped_instances),
            'message': f'Checked {checked_count} instances, stopped {len(stopped_instances)}'
        })
    }


def get_hourly_cost(instance_type):
    """
    Estimated on-demand hourly cost in USD for Mumbai region.
    """
    cost_map = {
        't2.micro': 0.0116,
        't2.small': 0.0230,
        't2.medium': 0.0464,
        't2.large': 0.0928,
        't3.micro': 0.0104,
        't3.small': 0.0208,
        't3.medium': 0.0416,
        't3.large': 0.0832,
        't3a.micro': 0.0094,
        'm5.large': 0.0960,
        'c5.large': 0.0850,
        'r5.large': 0.1260,
    }
    return cost_map.get(instance_type, 0.0500)