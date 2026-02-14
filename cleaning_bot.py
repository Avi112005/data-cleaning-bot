"""
🤖 Automated Data Cleaning Bot - Fixed Version
Cleans: duplicates, missing values, formatting, data types, and invalid values
"""

import pandas as pd
import os
import glob
import re

class CleaningBot:
    """Automated CSV data cleaning tool"""
    
    def __init__(self, filepath: str, verbose: bool = True):
        self.filepath = filepath
        self.verbose = verbose
        self.df_original = None
        self.df_cleaned = None
        self.stats = {
            'duplicates_removed': 0,
            'missing_values_filled': 0,
            'formatting_fixes': 0,
            'type_conversions': 0,
            'invalid_values_fixed': 0
        }
        self._load_data()
    
    def _load_data(self):
        """Load CSV file"""
        try:
            self.df_original = pd.read_csv(self.filepath)
            self.df_cleaned = self.df_original.copy()
            self._print(f"✓ Loaded: {len(self.df_original)} rows, {len(self.df_original.columns)} columns")
            return True
        except Exception as e:
            self._print(f"✗ Error loading file: {e}")
            return False
    
    def _print(self, msg: str):
        """Print if verbose"""
        if self.verbose:
            print(msg)
    
    def analyze(self):
        """Analyze data quality"""
        self._print("\n" + "="*60)
        self._print("📊 DATA QUALITY ANALYSIS")
        self._print("="*60)
        
        total_cells = len(self.df_original) * len(self.df_original.columns)
        missing_cells = self.df_original.isnull().sum().sum()
        duplicates = self.df_original.duplicated().sum()
        
        self._print(f"Total Rows: {len(self.df_original)}")
        self._print(f"Total Columns: {len(self.df_original.columns)}")
        self._print(f"Total Cells: {total_cells}")
        self._print(f"Missing Values: {missing_cells} ({missing_cells/total_cells*100:.2f}%)")
        self._print(f"Duplicate Rows: {duplicates}")
        
        missing_per_col = self.df_original.isnull().sum()
        if missing_per_col.sum() > 0:
            self._print("\nMissing Values per Column:")
            for col, count in missing_per_col[missing_per_col > 0].items():
                self._print(f"  - {col}: {count}")
    
    def remove_duplicates(self):
        """Remove duplicate rows"""
        before = len(self.df_cleaned)
        self.df_cleaned = self.df_cleaned.drop_duplicates(keep='first')
        removed = before - len(self.df_cleaned)
        
        if removed > 0:
            self._print(f"\n🔄 DUPLICATES: Removed {removed} rows")
            self.stats['duplicates_removed'] = removed
        else:
            self._print(f"\n🔄 DUPLICATES: No duplicates found")
    
    def handle_missing_values(self):
        """Handle missing values intelligently"""
        self._print(f"\n🔍 MISSING VALUES")
        
        total_filled = 0
        for col in self.df_cleaned.columns:
            missing_count = self.df_cleaned[col].isnull().sum()
            
            if missing_count > 0:
                if self.df_cleaned[col].dtype in ['float64', 'int64']:
                    median_val = self.df_cleaned[col].median()
                    self.df_cleaned[col].fillna(median_val, inplace=True)
                    self._print(f"  - {col}: filled {missing_count} with median ({median_val})")
                else:
                    mode_val = self.df_cleaned[col].mode()
                    if len(mode_val) > 0:
                        self.df_cleaned[col].fillna(mode_val[0], inplace=True)
                        self._print(f"  - {col}: filled {missing_count} with mode ({mode_val[0]})")
                
                total_filled += missing_count
        
        if total_filled == 0:
            self._print("  No missing values found")
        else:
            self._print(f"Total missing values filled: {total_filled}")
        
        self.stats['missing_values_filled'] = total_filled
    
    def fix_formats(self):
        """Fix inconsistent text formatting"""
        self._print(f"\n✨ FORMATTING & STANDARDIZATION")
        
        fixes = 0
        for col in self.df_cleaned.columns:
            if self.df_cleaned[col].dtype == 'object':
                before = self.df_cleaned[col].nunique()
                
                # Remove leading/trailing whitespace
                self.df_cleaned[col] = self.df_cleaned[col].str.strip()
                
                # Standardize capitalization
                # For name columns - Title Case
                if any(keyword in col.lower() for keyword in ['name', 'firstname', 'lastname', 'fullname']):
                    self.df_cleaned[col] = self.df_cleaned[col].str.title()
                else:
                    # For other columns - lowercase
                    self.df_cleaned[col] = self.df_cleaned[col].str.lower()
                
                # Remove extra internal whitespace
                self.df_cleaned[col] = self.df_cleaned[col].str.replace(r'\s+', ' ', regex=True)
                
                after = self.df_cleaned[col].nunique()
                if before != after:
                    self._print(f"  - {col}: {before} → {after} unique values")
                    fixes += (before - after)
        
        if fixes == 0:
            self._print("  No formatting issues found")
        
        self.stats['formatting_fixes'] = fixes
    
    def text_to_number(self, text):
        """Convert text numbers to digits (handles compound numbers like 'thirty-five')"""
        if pd.isna(text):
            return text
        
        text = str(text).lower().strip()
        
        # Dictionary of text numbers
        ones = {
            'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4,
            'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9,
            'ten': 10, 'eleven': 11, 'twelve': 12, 'thirteen': 13,
            'fourteen': 14, 'fifteen': 15, 'sixteen': 16, 'seventeen': 17,
            'eighteen': 18, 'nineteen': 19
        }
        
        tens = {
            'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50,
            'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90
        }
        
        scales = {
            'hundred': 100, 'thousand': 1000, 'million': 1000000
        }
        
        # Check if it's already a number
        try:
            return float(text)
        except:
            pass
        
        # Handle hyphenated compound numbers (e.g., "twenty-five", "thirty-five")
        if '-' in text:
            parts = text.split('-')
            if len(parts) == 2:
                first_part = parts[0].strip()
                second_part = parts[1].strip()
                
                # Get tens and ones
                tens_val = tens.get(first_part, 0)
                ones_val = ones.get(second_part, 0)
                
                if tens_val > 0 and ones_val > 0 and ones_val < 10:
                    return float(tens_val + ones_val)
        
        # Handle space-separated compound numbers (e.g., "twenty five")
        if ' ' in text:
            text = text.replace(' ', '-')
            return self.text_to_number(text)
        
        # Single word numbers
        if text in ones:
            return float(ones[text])
        if text in tens:
            return float(tens[text])
        if text in scales:
            return float(scales[text])
        
        # If no conversion possible, return original
        return text
    
    def fix_invalid_values(self):
        """Fix invalid/text values in numeric columns"""
        self._print(f"\n🔧 FIXING INVALID VALUES")
        
        invalid_fixed = 0
        
        for col in self.df_cleaned.columns:
            if self.df_cleaned[col].dtype == 'object':
                # Check if column name suggests it should be numeric
                if any(keyword in col.lower() for keyword in ['age', 'salary', 'price', 'amount', 'count', 'number', 'id', 'year']):
                    
                    # Try to convert text numbers to digits
                    for idx, val in enumerate(self.df_cleaned[col]):
                        if pd.notna(val):
                            original_val = str(val)
                            converted_val = self.text_to_number(val)
                            
                            # Only replace if conversion happened
                            if isinstance(converted_val, (int, float)) and str(converted_val) != original_val:
                                self.df_cleaned[col].iloc[idx] = converted_val
                                invalid_fixed += 1
        
        if invalid_fixed > 0:
            self._print(f"  Fixed {invalid_fixed} invalid text values")
        else:
            self._print("  No invalid values found")
        
        self.stats['invalid_values_fixed'] = invalid_fixed
    
    def correct_types(self):
        """Automatically correct data types"""
        self._print(f"\n📋 DATA TYPE CONVERSION")
        
        conversions = 0
        for col in self.df_cleaned.columns:
            original_dtype = self.df_cleaned[col].dtype
            
            # Check if column looks like a date
            if any(keyword in col.lower() for keyword in ['date', 'time', 'created', 'updated', 'born', 'hire']):
                try:
                    self.df_cleaned[col] = pd.to_datetime(self.df_cleaned[col], errors='coerce')
                    self._print(f"  - {col}: object → datetime")
                    conversions += 1
                    continue
                except:
                    pass
            
            # Try to convert to numeric
            if original_dtype == 'object':
                try:
                    numeric_col = pd.to_numeric(self.df_cleaned[col], errors='coerce')
                    # Check if conversion was successful for most values
                    successful = numeric_col.notna().sum()
                    total = len(self.df_cleaned)
                    
                    if successful / total > 0.8:  # At least 80% successful
                        # Check if all values are integers
                        if (numeric_col.dropna() == numeric_col.dropna().astype(int)).all():
                            self.df_cleaned[col] = numeric_col.astype('Int64')
                            self._print(f"  - {col}: object → integer")
                        else:
                            self.df_cleaned[col] = numeric_col
                            self._print(f"  - {col}: object → float")
                        conversions += 1
                except:
                    pass
        
        if conversions == 0:
            self._print("  All data types are appropriate")
        
        self.stats['type_conversions'] = conversions
    
    def clean(self) -> pd.DataFrame:
        """Run full cleaning pipeline"""
        self._print("\n" + "="*60)
        self._print("🤖 CLEANING BOT ACTIVATED")
        self._print("="*60)
        
        self.analyze()
        self.remove_duplicates()
        self.handle_missing_values()
        self.fix_formats()
        self.fix_invalid_values()
        self.correct_types()
        
        self._print("\n" + "="*60)
        self._print("✅ CLEANING COMPLETE!")
        self._print("="*60)
        self._print(f"Duplicates Removed: {self.stats['duplicates_removed']}")
        self._print(f"Missing Values Filled: {self.stats['missing_values_filled']}")
        self._print(f"Formatting Fixes: {self.stats['formatting_fixes']}")
        self._print(f"Invalid Values Fixed: {self.stats['invalid_values_fixed']}")
        self._print(f"Type Conversions: {self.stats['type_conversions']}")
        self._print("="*60 + "\n")
        
        return self.df_cleaned
    
    def save(self, output_path: str):
        """Save cleaned CSV"""
        try:
            self.df_cleaned.to_csv(output_path, index=False)
            file_size = os.path.getsize(output_path) / 1024
            self._print(f"💾 Saved: {output_path} ({file_size:.2f} KB)")
            return True
        except Exception as e:
            self._print(f"✗ Error saving file: {e}")
            return False


# ============================================================
# MAIN - AUTO DETECT AND CLEAN CSV FILES
# ============================================================

if __name__ == "__main__":
    
    # Find all CSV files in current directory
    csv_files = glob.glob("*.csv")
    
    # Exclude already cleaned files
    csv_files = [f for f in csv_files if not f.startswith("cleaned_")]
    
    if not csv_files:
        print("\n" + "="*60)
        print("❌ NO CSV FILES FOUND!")
        print("="*60)
        print("\nPlease place your CSV file in the same folder as this script.")
        print("Then run: python cleaning_bot.py")
        print("\nExample:")
        print("  1. Copy your_messy_data.csv to this folder")
        print("  2. Run: python cleaning_bot.py")
        print("  3. Get: cleaned_your_messy_data.csv")
        print("="*60 + "\n")
    else:
        print("\n" + "="*60)
        print("🚀 CLEANING BOT STARTED")
        print("="*60 + "\n")
        
        for csv_file in csv_files:
            print(f"\n📄 Processing: {csv_file}")
            print("-" * 60)
            
            # Initialize bot
            bot = CleaningBot(csv_file, verbose=True)
            
            # Clean the data
            cleaned_df = bot.clean()
            
            # Generate output filename
            name, ext = os.path.splitext(csv_file)
            output_file = f"cleaned_{name}.csv"
            
            # Save cleaned data
            bot.save(output_file)
            
            print(f"\n✨ Cleaned file created: {output_file}\n")
        
        print("="*60)
        print("✅ ALL FILES CLEANED SUCCESSFULLY!")
        print("="*60 + "\n")