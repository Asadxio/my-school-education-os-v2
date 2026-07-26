# Integration Marketplace Architecture

This document describes the design of the plug-and-play Integration Marketplace metadata, configuration schemas, and UI capabilities mappings.

## 1. Marketplace Metadata Schema

The Integration Marketplace dynamically renders active integration adapters based on metadata contracts:

```json
{
  "provider": "razorpay",
  "version": "1.0.0",
  "category": "payment",
  "supportedRegions": ["IN"],
  "capabilities": ["credit_card", "upi", "netbanking", "refunds"],
  "configurationSchema": {
    "type": "object",
    "properties": {
      "key_id": { "type": "string", "title": "Razorpay Key ID" },
      "key_secret": { "type": "string", "title": "Razorpay Key Secret", "writeOnly": true }
    },
    "required": ["key_id", "key_secret"]
  }
}
```

## 2. Dynamic Config Verification

When a tenant activates a marketplace provider:
1.  The UI dynamically renders the credential form using the `configurationSchema`.
2.  The input is encrypted using AES-256 and verified via a `CredentialValidator` adapter.
3.  Upon success, the provider is registered as active in the tenant's capabilities resolver.
