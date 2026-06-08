#!/usr/bin/env python3
"""
Simple script to retrieve SOXRisk schema from OpenPages instance
"""

import asyncio
import httpx
import json
from base64 import b64encode

async def get_risk_schema():
    """Fetch and display the SOXRisk schema"""
    
    # OpenPages connection details
    base_url = "http://na4.services.cloud.techzone.ibm.com:45439/openpages/"
    username = "OpenPagesAdministrator"
    password = "OpenPagesAdministrator"
    
    # Create basic auth header
    credentials = f"{username}:{password}"
    encoded_credentials = b64encode(credentials.encode()).decode()
    headers = {
        "Authorization": f"Basic {encoded_credentials}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }
    
    print("Fetching SOXRisk type definition from OpenPages...")
    print("=" * 80)
    print(f"URL: {base_url}")
    print(f"Username: {username}")
    print("=" * 80)
    
    async with httpx.AsyncClient(verify=False, timeout=30.0, follow_redirects=True) as client:
        try:
            # Get the type definition for SOXRisk
            # Standard OpenPages uses /opgrc/api/v2/types/{type_name} path
            url = f"{base_url}opgrc/api/v2/types/SOXRisk"
            print(f"\nRequesting: {url}")
            
            response = await client.get(url, headers=headers)
            
            print(f"Response status: {response.status_code}")
            if response.status_code != 200:
                print(f"Response headers: {dict(response.headers)}")
                print(f"Response body: {response.text[:500]}")
            
            response.raise_for_status()
            
            # Check response content
            print(f"Response content-type: {response.headers.get('content-type')}")
            print(f"Response length: {len(response.content)} bytes")
            
            if len(response.content) == 0:
                print("❌ ERROR: Empty response from server")
                print("This might indicate authentication issues or incorrect API endpoint")
                return
            
            print(f"Response preview: {response.text[:200]}")
            
            type_def = response.json()
            
            print(f"\n✓ Successfully retrieved SOXRisk schema")
            print("=" * 80)
            print(f"Object Type: {type_def.get('type_id', 'Unknown')}")
            print(f"Display Name: {type_def.get('display_name', 'Unknown')}")
            print(f"Description: {type_def.get('description', 'N/A')}")
            print("\n" + "=" * 80)
            print("AVAILABLE FIELDS:")
            print("=" * 80)
            
            # Get field definitions
            field_definitions = type_def.get('field_definitions', [])
            
            if not field_definitions:
                print("No field definitions found")
                return
            
            # Group fields by prefix
            field_groups = {}
            system_fields = []
            
            for field in field_definitions:
                field_name = field.get('name', '')
                field_type = field.get('type', 'Unknown')
                required = field.get('required', False)
                
                if ':' in field_name:
                    prefix = field_name.split(':', 1)[0]
                    if prefix not in field_groups:
                        field_groups[prefix] = []
                    field_groups[prefix].append(field)
                else:
                    system_fields.append(field)
            
            # Print system fields
            if system_fields:
                print("\n📋 SYSTEM FIELDS:")
                print("-" * 80)
                for field in system_fields:
                    field_name = field.get('name', '')
                    field_type = field.get('type', 'Unknown')
                    required = "✓ Required" if field.get('required', False) else ""
                    print(f"  • {field_name:<40} [{field_type}] {required}")
            
            # Print custom field groups
            for prefix in sorted(field_groups.keys()):
                print(f"\n📁 {prefix} FIELDS:")
                print("-" * 80)
                for field in field_groups[prefix]:
                    field_name = field.get('name', '')
                    field_type = field.get('type', 'Unknown')
                    required = "✓ Required" if field.get('required', False) else ""
                    
                    # Show enum values if available
                    enum_info = ""
                    if field_type in ['ENUM_TYPE', 'MULTI_VALUE_ENUM']:
                        enum_values = field.get('enum_values', [])
                        if enum_values:
                            enum_info = f" → Values: {', '.join(enum_values[:3])}{'...' if len(enum_values) > 3 else ''}"
                    
                    print(f"  • {field_name:<40} [{field_type}] {required}{enum_info}")
            
            print("\n" + "=" * 80)
            print(f"Total fields: {len(field_definitions)}")
            print("=" * 80)
            
            # Look for the specific fields mentioned in the screenshot
            print("\n🔍 SEARCHING FOR RISK ASSESSMENT FIELDS:")
            print("-" * 80)
            search_terms = [
                "appetite", "commentary", "feedback", "inherent", "impact", 
                "likelihood", "rating", "control", "effectiveness", "residual"
            ]
            
            found_fields = []
            for field in field_definitions:
                field_name = field.get('name', '').lower()
                if any(term in field_name for term in search_terms):
                    found_fields.append(field)
            
            if found_fields:
                print("\n✓ Found matching fields:")
                for field in found_fields:
                    field_name = field.get('name', '')
                    field_type = field.get('type', 'Unknown')
                    print(f"  • {field_name:<40} [{field_type}]")
            else:
                print("  ⚠️  No risk assessment fields found matching the search terms")
                print("  💡 The fields may need to be created in OpenPages first")
            
            # Save full schema to file for reference
            with open('soxrisk_schema.json', 'w') as f:
                json.dump(type_def, f, indent=2)
            print(f"\n💾 Full schema saved to: soxrisk_schema.json")
            
        except httpx.HTTPStatusError as e:
            print(f"\n❌ HTTP Error: {e.response.status_code}")
            print(f"Response: {e.response.text}")
        except Exception as e:
            print(f"\n❌ ERROR: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(get_risk_schema())

# Made with Bob
