import pandas as pd
from datetime import datetime

class ExcelReporter:
    @staticmethod
    def write_excel(file_path, detail_list, brief_list, plagiarism_list):
        """Write the comparison results to an Excel file with dynamic columns."""
        try:
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # Helper to filter columns based on available data
                def get_df(data_list):
                    if not data_list:
                        return pd.DataFrame()
                    
                    df = pd.DataFrame(data_list)
                    
                    # Define all possible columns and their mapping
                    all_cols = {
                        'judge': "判定结果",
                        'cos': "余弦相似度",
                        'jac': "Jaccard相似度",
                        'simhash': "SimHash相似度",
                        'ngram': "N-Gram相似度",
                        'pic': "图片相似度",
                        'left': "文档1名称",
                        'weight_str': "平均文本相似度",
                        'right': "文档2名称",
                        'weight_val': "加权结果(数值)"
                    }
                    
                    # Filter columns that actually have data (not '-')
                    available_cols = []
                    for col_key in all_cols.keys():
                        if col_key in df.columns:
                            # If all entries are '-', we might want to hide it, 
                            # but simpler is to check if the selection was active.
                            # We can check the first row's value.
                            if not df.empty and df.iloc[0].get(col_key) != "-":
                                available_cols.append(col_key)
                    
                    # Mandatory columns if present
                    for mandatory in ['judge', 'left', 'right', 'weight_str', 'weight_val']:
                        if mandatory in df.columns and mandatory not in available_cols:
                            available_cols.append(mandatory)
                            
                    # Reorder and rename
                    # Target order
                    ordered_keys = ['judge', 'cos', 'jac', 'simhash', 'ngram', 'pic', 'weight_str', 'left',  'right', 'weight_val']
                    final_cols = [k for k in ordered_keys if k in available_cols]
                    
                    df = df[final_cols]
                    df.columns = [all_cols[k] for k in final_cols]
                    return df

                # Sheet 1: Detailed Results
                df_detail = get_df(detail_list)
                if df_detail.empty:
                    df_detail = pd.DataFrame(columns=["判定结果", "文档1名称", "文档2名称", "加权结果(数值)"])
                df_detail.to_excel(writer, sheet_name='详细结果', index=False)
                
                # Sheet 2: Brief Results
                df_brief = get_df(brief_list)
                if df_brief.empty:
                    df_brief = pd.DataFrame(columns=["判定结果", "文档1名称", "文档2名称", "加权结果(数值)"])
                df_brief.to_excel(writer, sheet_name='简略结果', index=False)
                
                # Sheet 3: Plagiarism List
                df_plagiarism = pd.DataFrame(plagiarism_list) if plagiarism_list else pd.DataFrame(columns=["文件名"])
                if not df_plagiarism.empty:
                    df_plagiarism.columns = ["文件名"]
                    df_plagiarism.drop_duplicates(inplace=True)
                df_plagiarism.to_excel(writer, sheet_name='抄袭名单', index=False)
                    
            print(f"Results successfully saved to {file_path}")
        except Exception as e:
            print(f"Error writing Excel file: {e}")
