# Lease Renewal System - API Documentation

## API Overview
RESTful API design for the Lease Renewal System with secure endpoints for managing leases, notifications, and documents.

## Base URL
```
https://api.leaserenewal.com/v1
```

## Authentication
All endpoints require Bearer token authentication:
```
Authorization: Bearer <token>
```

## Endpoints

### 1. Lease Management

#### Get All Leases
```http
GET /leases
```
Query Parameters:
- `status`: Filter by lease status
- `start_date`: Filter by start date
- `end_date`: Filter by end date
- `page`: Page number
- `limit`: Items per page

Response:
```json
{
  "leases": [
    {
      "id": "uuid",
      "property_id": "uuid",
      "tenant_id": "uuid",
      "status": "Active",
      "start_date": "2024-01-01",
      "end_date": "2024-12-31"
    }
  ],
  "total": 100,
  "page": 1
}
```

#### Get Specific Lease
```http
GET /leases/{lease_id}
```

#### Create Lease Renewal
```http
POST /leases/{lease_id}/renewals
```
Request Body:
```json
{
  "new_monthly_rent": 1500.00,
  "renewal_term_months": 12,
  "effective_date": "2024-01-01"
}
```

### 2. Notification Management

#### Send Renewal Notification
```http
POST /notifications
```
Request Body:
```json
{
  "type": "RENEWAL_INQUIRY",
  "recipient_id": "uuid",
  "recipient_type": "TENANT",
  "lease_id": "uuid",
  "template_id": "uuid"
}
```

#### Get Response Status
```http
GET /responses/{lease_id}
```

### 3. Document Management

#### Generate Lease Document
```http
POST /documents
```
Request Body:
```json
{
  "lease_id": "uuid",
  "document_type": "RENEWAL_AGREEMENT",
  "template_id": "uuid"
}
```

#### Get Document Status
```http
GET /documents/{document_id}
```

## Error Handling
Standard HTTP status codes with detailed error messages:
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable message",
    "details": {}
  }
}
``` 