# 🤖 AWS Automated Cost Optimizer

> **Automatically stops idle EC2 instances, saves money, logs every action, and shows everything on a live dashboard — zero human effort needed.**

<br/>

[![AWS](https://img.shields.io/badge/AWS-Free%20Tier-orange?style=for-the-badge&logo=amazon-aws)](https://aws.amazon.com/free/)
[![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)](https://python.org)
[![Region](https://img.shields.io/badge/Region-Mumbai%20ap--south--1-yellow?style=for-the-badge&logo=amazon-aws)](https://aws.amazon.com)
[![Serverless](https://img.shields.io/badge/Architecture-Serverless-green?style=for-the-badge)](https://aws.amazon.com/lambda/)

<br/>

---

## 🌐 Live Demo

**Dashboard Link:** `http://cost-optimizer-dashboard-[yourname].s3-website.ap-south-1.amazonaws.com`

---

## 🎯 What This Project Does (In Simple Words)

Normally on AWS, people **forget to stop EC2 servers** when they are not using them.  
Those idle servers keep charging money 24/7 even though no one is using them.

This project **automatically detects idle servers and stops them** — without any human involvement.

> Think of it like a smart electricity board that automatically switches OFF lights when no one is in the room.

---

## ✅ Implemented Features

| Feature | Description |
|---|---|
| 🤖 **Auto-Stop Idle EC2** | Checks CPU every 15 min. If CPU < 5% for 30 min → instance is stopped automatically |
| 🛡️ **Protection Tag** | Tag any instance `cost-optimizer: keep-running` → optimizer will never touch it |
| 💰 **Savings Calculator** | Calculates and stores estimated $/hour saved per instance type |
| 📧 **Email Alerts via SNS** | Sends a detailed email report every time an instance is auto-stopped |
| 📋 **History Log** | Every optimization action is permanently saved in DynamoDB with timestamp |
| 📊 **Live Dashboard** | S3-hosted website shows real-time instance status, savings, and history |
| 🔄 **Auto Refresh** | Dashboard auto-refreshes every 30 seconds — always shows latest data |
| 🌐 **REST API** | API Gateway exposes `/metrics` and `/history` endpoints for the dashboard |

---

## 🏗️ Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         AWS CLOUD (Mumbai)                           │
│                                                                       │
│   ┌─────────────┐   fires every    ┌──────────────────────────────┐ │
│   │ EventBridge │   15 minutes     │   Lambda Function #1         │ │
│   │  Scheduler  │ ───────────────► │   cost-optimizer-engine      │ │
│   └─────────────┘                  └──────────┬───────────────────┘ │
│                                               │                       │
│                        ┌──────────────────────┼────────────────┐    │
│                        │                      │                │    │
│                        ▼                      ▼                ▼    │
│               ┌────────────────┐   ┌──────────────┐  ┌─────────────┐│
│               │  CloudWatch    │   │     EC2      │  │  DynamoDB   ││
│               │  Get CPU %     │   │  Stop idle   │  │  Save log   ││
│               │  (last 30 min) │   │  instance    │  │  entry      ││
│               └────────────────┘   └──────────────┘  └──────┬──────┘│
│                                                              │       │
│                                                              ▼       │
│                                                      ┌─────────────┐ │
│                                                      │     SNS     │ │
│                                                      │ Send email  │ │
│                                                      │   alert     │ │
│                                                      └─────────────┘ │
│                                                                       │
│   ┌──────────────────────────────────────────────────────────────┐  │
│   │                     DASHBOARD FLOW                            │  │
│   │                                                               │  │
│   │  ┌─────────────┐  calls every  ┌─────────────────────────┐  │  │
│   │  │  S3 Static  │   30 seconds  │     API Gateway         │  │  │
│   │  │  Website    │ ────────────► │  GET /metrics           │  │  │
│   │  │ (Dashboard) │ ◄──────────── │  GET /history           │  │  │
│   │  └─────────────┘   JSON data   └────────────┬────────────┘  │  │
│   │                                              │               │  │
│   │                                              ▼               │  │
│   │                               ┌─────────────────────────┐   │  │
│   │                               │   Lambda Function #2    │   │  │
│   │                               │   cost-optimizer-api    │   │  │
│   │                               │  Reads EC2 + DynamoDB   │   │  │
│   │                               └─────────────────────────┘   │  │
│   └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Complete Flow — Exactly What Happens Step by Step

### 🕐 Every 15 Minutes — The Optimizer Flow

```
STEP 1 — EventBridge Scheduler wakes up
│
│   "It's time! 15 minutes are done."
│   EventBridge fires a trigger signal to Lambda Function #1
│
▼
STEP 2 — Lambda Function #1 starts running (cost-optimizer-engine)
│
│   Lambda wakes up and says:
│   "Let me check all running EC2 instances in Mumbai region"
│
▼
STEP 3 — Lambda asks EC2: "Who is currently running?"
│
│   EC2 replies with a list of all RUNNING instances
│   Example: [test-idle-server, my-web-server]
│
▼
STEP 4 — For each running instance, Lambda checks the Tag
│
│   Does the instance have tag: cost-optimizer = keep-running?
│   YES → Skip this instance (it is protected) ⏭️
│   NO  → Continue to check CPU ✅
│
▼
STEP 5 — Lambda asks CloudWatch: "What was the CPU for last 30 minutes?"
│
│   CloudWatch replies: "Average CPU was 0.5%"
│
▼
STEP 6 — Lambda decides what to do
│
│   CPU >= 5%  → Instance is being used → Leave it running ▶️
│   CPU <  5%  → Instance is IDLE → Stop it now! ⏹️
│
▼
STEP 7 — Lambda tells EC2: "Stop this idle instance"
│
│   EC2 stops the instance
│   Instance state changes: running → stopping → stopped
│
▼
STEP 8 — Lambda saves a log to DynamoDB
│
│   Saves: instance ID, name, type, CPU%, savings, timestamp
│   This becomes the history shown on dashboard
│
▼
STEP 9 — Lambda tells SNS: "Send an email alert"
│
│   SNS sends an email to your inbox with:
│   - Which instance was stopped
│   - What was the CPU%
│   - How much money was saved per hour
│
▼
STEP 10 — Lambda finishes and goes back to sleep
│
│   Done! Lambda stops running (costs nothing while sleeping)
│   Waits for EventBridge to wake it up again in 15 minutes
│
▼
(Repeat from STEP 1 every 15 minutes, forever)
```

---

### 🖥️ When You Open the Dashboard — The API Flow

```
STEP 1 — You open the S3 website URL in your browser
│
│   Browser loads index.html from S3
│   The page renders with beautiful dark UI
│
▼
STEP 2 — JavaScript in the page calls the API
│
│   Browser sends HTTP GET request to:
│   https://[your-api].execute-api.ap-south-1.amazonaws.com/prod/metrics
│   https://[your-api].execute-api.ap-south-1.amazonaws.com/prod/history
│
▼
STEP 3 — API Gateway receives the request
│
│   API Gateway is like a security guard + router
│   It checks the request and forwards it to Lambda Function #2
│
▼
STEP 4 — Lambda Function #2 runs (cost-optimizer-api)
│
│   For /metrics request:
│   → Talks to EC2: "Give me all instances and their states"
│   → Talks to DynamoDB: "Count total optimizations and savings"
│   → Builds a JSON response with all the data
│
│   For /history request:
│   → Talks to DynamoDB: "Give me last 20 log entries"
│   → Sorts them newest first
│   → Builds a JSON response
│
▼
STEP 5 — API Gateway sends the JSON back to your browser
│
│   Response travels: Lambda → API Gateway → Your Browser
│
▼
STEP 6 — Dashboard JavaScript updates the UI
│
│   Numbers animate on the stat cards
│   EC2 instance table gets populated
│   Optimization history list appears
│   "Updated: Jun 23, 11:45 PM" timestamp updates
│
▼
STEP 7 — 30 second countdown restarts
│
│   Dashboard waits 30 seconds
│   Then repeats from STEP 2 automatically
│   Always showing fresh data
```

---

## 🛠️ AWS Services Used

| Service | Role in Project | Free Tier |
|---|---|---|
| **Lambda** | Runs optimizer engine + dashboard API | 1M requests/month FREE |
| **EC2** | The server being monitored & auto-stopped | 750 hrs/month FREE |
| **CloudWatch** | Provides CPU metrics for EC2 | 1M API calls FREE |
| **EventBridge** | Triggers Lambda every 15 minutes | 14M events/month FREE |
| **DynamoDB** | Stores all optimization history logs | 25GB always FREE |
| **SNS** | Sends email alerts when instance is stopped | 1M publishes FREE |
| **API Gateway** | Exposes REST endpoints for the dashboard | 1M calls/month FREE |
| **S3** | Hosts the dashboard website publicly | 5GB + 20K GETs FREE |

---

## 📁 Project Structure

```
aws-cost-optimizer/
│
├── lambda/
│   ├── cost_optimizer_engine.py    # Lambda 1: Checks EC2 CPU, stops idle instances
│   └── cost_optimizer_api.py       # Lambda 2: Dashboard REST API (metrics + history)
│
├── frontend/
│   └── index.html                  # Live dashboard (dark theme, animated)
│
└── README.md
```

---

## ⚙️ Setup Summary

| Step | What You Do |
|---|---|
| 1 | Create IAM Role with EC2, CloudWatch, DynamoDB, SNS, Lambda permissions |
| 2 | Launch EC2 t2.micro instance (Free Tier) |
| 3 | Create SNS Topic → Subscribe your email → Confirm email |
| 4 | Create DynamoDB table `cost-optimizer-logs` |
| 5 | Create Lambda `cost-optimizer-engine` → paste code → set SNS env variable |
| 6 | Create Lambda `cost-optimizer-api` → paste code |
| 7 | Create API Gateway with `/metrics` and `/history` GET endpoints |
| 8 | Enable CORS on both resources → Deploy to `prod` stage |
| 9 | Create EventBridge Schedule → rate 15 minutes → target Lambda engine |
| 10 | Create S3 bucket → enable static hosting → upload index.html → get URL |

---

## 🗑️ How to STOP the Project (Save Your AWS Credits)

> ⚠️ Do this when you are not using the project to avoid any charges

### What to Stop/Disable:

| Resource | Action | How |
|---|---|---|
| **EC2 Instance** | **STOP** (not terminate) | EC2 → Instances → Select → Instance State → Stop |
| **EventBridge Schedule** | **DISABLE** | EventBridge → Scheduler → Schedules → Select → Disable |

### What to KEEP running (completely free, no cost):

| Resource | Why Safe to Keep |
|---|---|
| Lambda functions | Only charges when it runs. Disabled EventBridge = Lambda never runs |
| API Gateway | 1M calls/month free. Dashboard has no users so no calls happen |
| DynamoDB | Always free up to 25GB. Stores data silently with no cost |
| SNS Topic | Only charges when it sends. No Lambda = no sends |
| S3 bucket | Static file sitting there costs near zero |

---

## ▶️ How to RESTART the Project Next Time

Just 2 steps:

```
1. Start EC2
   EC2 → Instances → Select instance → Instance State → Start

2. Enable EventBridge Schedule
   EventBridge → Scheduler → Schedules → Select → Enable

Done! Everything works again immediately. ✅
```

> Lambda, API Gateway, DynamoDB, SNS, S3 — all were never stopped,  
> so the dashboard URL and API URLs are still the same and still work.

---

## 💼 Project Description

> *"I built an Automated AWS Cost Optimizer. The problem I solved is that people forget to stop EC2 servers when not in use, which wastes money. My system automatically checks all running EC2 instances every 15 minutes using EventBridge and Lambda. It pulls CPU metrics from CloudWatch, and if any instance has CPU below 5% for 30 minutes — meaning it's idle — Lambda automatically stops it. The action gets logged in DynamoDB and an email alert is sent via SNS. I also built a live dashboard hosted on S3 that shows real-time savings, instance status, and full optimization history using API Gateway and a second Lambda function. Everything runs serverless on AWS Free Tier with zero manual effort."*

---

## 🙋 Author

Built with ❤️ on AWS Free Tier — Mumbai Region (ap-south-1)
