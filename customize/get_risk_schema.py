#!/usr/bin/env python3
"""
Script to retrieve SOXRisk schema from OpenPages instance
This will show all available fields for the Risk object type
"""

import asyncio
import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.app.core.openpages_client import OpenPagesClient
from src.app.config.settings import settings

async def get_risk_schema():
    """Fetch and display the SOXRisk schema"""
    
    # Use the settings loaded from .env file
    print(f"Using OpenPages instance: {settings.OPENPAGES_BASE_URL}")
    print(f"Authentication type: {settings.OPENPAGES_AUTHENTICATION_TYPE}")
    print(f"Username: {settings.OPENPAGES_USERNAME}")
    
    # Create OpenPages client
    client = OpenPagesClient(settings)
    
    try:
        print("Fetching SOXRisk type definition from OpenPages...")
        print("=" * 80)
        
        # Get the type definition for SOXRisk
        type_def = await client.get_type_definition("SOXRisk")
        
        if not type_def:
            print("ERROR: Could not retrieve SOXRisk type definition")
            return
        
        print(f"\nObject Type: {type_def.get('type_id', 'Unknown')}")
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
            for field in found_fields:
                field_name = field.get('name', '')
                field_type = field.get('type', 'Unknown')
                print(f"  ✓ {field_name:<40} [{field_type}]")
        else:
            print("  ⚠️  No risk assessment fields found matching the search terms")
            print("  💡 The fields may need to be created in OpenPages first")
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()

if __name__ == "__main__":
    asyncio.run(get_risk_schema())

# Made with Bob
