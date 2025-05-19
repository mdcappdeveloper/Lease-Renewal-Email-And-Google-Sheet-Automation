Lease Renewal Process - Complete User Interaction Flow
Overview
This document outlines the step-by-step process for handling lease renewals, ensuring smooth communication between tenants, owners, and property management. This process is designed to be implemented in ClickUp for improved tracking and automation.
________________________________________
 Lease Renewal Process Flow
1. Lease End Approaching (60-75 Days Before Expiry)
•	Trigger: Lease is nearing its end.
•	Maurice or Assistant receives an automatic reminder from Buildium or Calendar.
•	Task is created in ClickUp to initiate the renewal process.
________________________________________
 2. Send Renewal Notifications
•	Assistant Actions: 
o	In Buildium, create a Renewal Notification Task for the tenant.
o	Buildium automatically sends a notification to the tenant asking: 
	Do you want to renew your lease?
o	Send an email to the property owner asking: 
	Would you like to renew with this tenant?
	If yes, do you want to increase rent? By how much?
o	Update Google Sheets (or ClickUp Custom Fields) with: 
	"Renewal Email Sent" status
	Owner Contacted status
________________________________________
 3. Tenant Response Received
•	If Tenant Wants to Renew: 
o	Assistant updates Google Sheet/ClickUp status as "Renewing".
o	Maurice is notified (if needed).
o	If not already done, Assistant follows up with the owner for final decision.
•	If Tenant Does Not Want to Renew: 
o	Move-out process is triggered (separate workflow).
________________________________________
 4. Owner Response Received
•	If Owner Approves Renewal: 
o	Assistant updates Google Sheets/ClickUp.
o	Assistant creates a ClickUp Task: "[Property Address] - Lease Renewal".
o	The task includes: 
	Lease term (1 year, 2 years, etc.)
	Rent increase (if applicable)
•	If Owner Declines Renewal: 
o	Move-out process is initiated (separate workflow).
________________________________________
 5. Draft Lease Renewal
•	Assistant Actions: 
o	Draft the lease renewal using a pre-filled DocuSign template.
o	If Maurice needs to review: Send for approval before sending to the tenant.
o	If no review is needed: Send directly via DocuSign.
o	Send lease renewal to Tenant (first signer).
o	Send lease renewal to Maurice (second signer, if required).
________________________________________
 6. Lease Signed & Processed
•	Tenant & Maurice complete the signing process via DocuSign.
•	Assistant Actions: 
o	Upload signed lease to Buildium.
o	Forward the signed lease to Kathy (Accounting).
o	Update Google Sheets/ClickUp: 
	"Lease Signed" ✅
	"Lease Uploaded" ✅
________________________________________
 7. Calendar & Billing Updates
•	Kathy Actions (Accounting): 
o	Update the existing calendar event (lease end date extended instead of creating a new one).
o	Create renewal fee charge for the owner in the accounting system.
________________________________________



 Tools Used in This Process
Tool	Purpose
Buildium	Lease management & tenant notifications
Gmail	Owner & accounting communication
Google Sheets	Status tracking (to be replaced with ClickUp)
ClickUp	Task & workflow management
DocuSign	Sending & signing renewals
Dropbox	Storing media & inspection reports
Google Calendar	Lease end date tracking

