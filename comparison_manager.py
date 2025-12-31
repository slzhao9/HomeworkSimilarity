import os
import time
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from document_processor import DocumentProcessor
from similarity_engine import SimilarityEngine
from excel_reporter import ExcelReporter

class ComparisonManager:
    def __init__(self, log_callback=None):
        self.log_callback = log_callback

    def log(self, message):
        if self.log_callback:
            self.log_callback(message)
        print(message)

    def scan_files(self, root_dir):
        """Recursively scan for .docx and .txt files."""
        file_paths = []
        for root, dirs, files in os.walk(root_dir):
            for file in files:
                if file.lower().endswith(('.docx', '.txt')):
                    file_paths.append(os.path.join(root, file))
        return file_paths

    def process_file(self, file_path, pic_sim_flag, ik_flag):
        """Read file and prepare entity for comparison."""
        try:
            text = DocumentProcessor.read_file_text(file_path)
            words = DocumentProcessor.segment(text, use_smart=ik_flag)
            self.log(f"文件 '{os.path.basename(file_path)}' (大小: {len(text)} 字符) -> 提取到 {len(words)} 个有效词语")
            if len(words) > 0:
                # Prioritize multi-character words for log readability, showing first 8
                meaningful = [w for w in words if len(w) > 1]
                display_list = meaningful[:8] if meaningful else words[:8]
                sample = ", ".join(display_list)
                self.log(f"  词语样本: {sample}...")
            else:
                self.log(f"警告: 文件 '{os.path.basename(file_path)}' 无有效内容 (可能是非中文或读取失败)")
            
            images_hashes = []
            if pic_sim_flag and file_path.lower().endswith('.docx'):
                image_streams = DocumentProcessor.get_docx_images(file_path)
                for stream in image_streams:
                    images_hashes.append(SimilarityEngine.get_phash(stream))
            
            # Pre-calculate SimHash and N-Grams for performance optimization
            simhash_val = SimilarityEngine.get_simhash(words)
            ngram_set = SimilarityEngine.get_ngrams(words, n=2)
            
            return {
                'path': file_path,
                'words': words,
                'simhash_val': simhash_val,
                'ngram_set': ngram_set,
                'image_hashes': images_hashes
            }
        except Exception as e:
            err_msg = str(e)
            if "警告:" in err_msg:
                self.log(f"{err_msg} (文件: {os.path.basename(file_path)})")
            else:
                self.log(f"处理文件 {os.path.basename(file_path)} 出错: {e}")
            return {'path': file_path, 'words': [], 'simhash_val': 0, 'ngram_set': [], 'image_hashes': []}

    def compare_pair(self, doc_left, doc_right, params):
        """Compare two documents and return result entity."""
        pic_sim_flag = params.get('pic_flag', False)
        threshold = params.get('threshold', 0.9)
        weights = params.get('weights', {})
        active_algs = params.get('active_algs', [])
        
        scores = {}
        # Weighted text similarity calculation
        if 'cos' in active_algs and weights.get('cos', 0) > 0:
            scores['cos'] = SimilarityEngine.cosine_similarity(doc_left['words'], doc_right['words'])
            
        if 'jac' in active_algs and weights.get('jac', 0) > 0:
            scores['jac'] = SimilarityEngine.jaccard_similarity(doc_left['words'], doc_right['words'])
            
        if 'simhash' in active_algs and weights.get('simhash', 0) > 0:
            # Use pre-calculated SimHash for O(1) comparison
            h1 = doc_left['simhash_val']
            h2 = doc_right['simhash_val']
            if h1 == 0 or h2 == 0:
                scores['simhash'] = 0.0
            else:
                x = h1 ^ h2
                dist = 0
                while x:
                    x &= x - 1
                    dist += 1
                scores['simhash'] = (64 - dist) / 64.0
            
        if 'ngram' in active_algs and weights.get('ngram', 0) > 0:
            # Use pre-calculated N-Gram sets for optimized Jaccard
            ng1 = set(doc_left['ngram_set'])
            ng2 = set(doc_right['ngram_set'])
            intersection = ng1.intersection(ng2)
            union = ng1.union(ng2)
            scores['ngram'] = len(intersection) / len(union) if union else 0.0
        
        avg_pic_sim = 0.0
        has_images = False
        if pic_sim_flag:
            has_images = len(doc_left['image_hashes']) > 0 or len(doc_right['image_hashes']) > 0
            if doc_left['image_hashes'] and doc_right['image_hashes']:
                max_sims = []
                for h_l in doc_left['image_hashes']:
                    best_match = 0.0
                    for h_r in doc_right['image_hashes']:
                        sim = SimilarityEngine.phash_similarity(h_l, h_r)
                        if sim > best_match: best_match = sim
                        if sim > 0.9: break
                    max_sims.append(best_match)
                avg_pic_sim = sum(max_sims) / len(max_sims)
            scores['pic'] = avg_pic_sim
            
        weighted_sim = SimilarityEngine.calculate_weighted_similarity(scores, weights)
        
        # Plagiarism flagging
        judge_result = ""
        is_plagiarism = False
        cos_val = scores.get('cos', 0.0)
        jac_val = scores.get('jac', 0.0)
        
        if weighted_sim >= threshold or cos_val > 0.95 or jac_val > 0.95 or avg_pic_sim > 0.95:
            judge_result = "疑似抄袭"
            is_plagiarism = True
            
        return {
            'judge': judge_result,
            'cos': f"{cos_val:.2%}" if 'cos' in active_algs else "-",
            'pic': f"{avg_pic_sim:.2%}" if pic_sim_flag else "-",
            'jac': f"{jac_val:.2%}" if 'jac' in active_algs else "-",
            'simhash': f"{scores.get('simhash', 0.0):.2%}" if 'simhash' in active_algs else "-",
            'ngram': f"{scores.get('ngram', 0.0):.2%}" if 'ngram' in active_algs else "-",
            'left': doc_left['path'],
            'weight_str': f"{weighted_sim:.2%}",
            'right': doc_right['path'],
            'weight_val': weighted_sim,
            'is_plagiarism': is_plagiarism
        }

    def run_comparison(self, path, ik_flag, pic_flag, threshold, mode, multi_thread, active_algs, weights):
        start_time = time.time()
        self.log(f"开始扫描文档, 当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if mode == "模式2今年与往年":
            this_year_dir = os.path.join(path, "今年")
            history_dir = os.path.join(path, "往年")
            if not os.path.exists(this_year_dir) or not os.path.exists(history_dir):
                self.log("错误: 模式2要求目录下存在'今年'和'往年'文件夹")
                return
            this_year_paths = self.scan_files(this_year_dir)
            history_paths = self.scan_files(history_dir)
            all_paths = list(set(this_year_paths + history_paths))
        else:
            all_paths = self.scan_files(path)
            this_year_paths = all_paths
            history_paths = []

        self.log(f"文档扫描完成, 共计 {len(all_paths)} 个文件 (今年: {len(this_year_paths)}, 往年: {len(history_paths)})")
        
        doc_entities = {}
        max_workers = os.cpu_count() if multi_thread else 1
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_path = {executor.submit(self.process_file, p, pic_flag, ik_flag): p for p in all_paths}
            for future in as_completed(future_to_path):
                path_key = future_to_path[future]
                try:
                    doc_entities[path_key] = future.result()
                except Exception as exc:
                    self.log(f"读取 {path_key} 产生异常: {exc}")

        self.log("文档读取完成, 开始计算相似度...")
        
        detail_results = []
        brief_results = {}
        plagiarism_set = set()
        
        pairs_to_compare = []
        if mode == "模式2今年与往年":
            for i in range(len(this_year_paths)):
                for j in range(i + 1, len(this_year_paths)):
                    pairs_to_compare.append((this_year_paths[i], this_year_paths[j]))
            for p_this in this_year_paths:
                for p_hist in history_paths:
                    pairs_to_compare.append((p_this, p_hist))
        else:
            for i in range(len(all_paths)):
                for j in range(i + 1, len(all_paths)):
                    pairs_to_compare.append((all_paths[i], all_paths[j]))

        if not pairs_to_compare:
            self.log("没有发现可比对的文档对。")
            return

        # Prepare parameters with active algorithms and normalized weights
        norm_weights = {}
        active_total_weight = sum(weights.get(k, 0) for k in active_algs)
        if active_total_weight > 0:
            for k in active_algs:
                norm_weights[k] = weights.get(k, 0) / active_total_weight
        else:
            # Fallback if no weights set for active algs but they are selected
            for k in active_algs:
                norm_weights[k] = 1.0 / len(active_algs)

        params = {
            'pic_flag': pic_flag, 
            'threshold': threshold, 
            'weights': norm_weights,
            'active_algs': active_algs
        }
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            future_to_pair = {executor.submit(self.compare_pair, doc_entities[p1], doc_entities[p2], params): (p1, p2) for p1, p2 in pairs_to_compare}
            for future in as_completed(future_to_pair):
                res = future.result()
                detail_results.append(res)
                
                if res['is_plagiarism']:
                    plagiarism_set.add(res['left'])
                    plagiarism_set.add(res['right'])
                
                l_path, r_path = res['left'], res['right']
                if l_path not in brief_results: brief_results[l_path] = []
                brief_results[l_path].append(res)
                
                res_swapped = res.copy()
                res_swapped['left'], res_swapped['right'] = r_path, l_path
                if r_path not in brief_results: brief_results[r_path] = []
                brief_results[r_path].append(res_swapped)

        sorted_detail = sorted(detail_results, key=lambda x: x['weight_val'], reverse=True)
        if len(sorted_detail) > 100000:
            self.log(f"详细结果超过10万行 ({len(sorted_detail)}对), 仅在Excel中保留简略结果。")
            sorted_detail = [{
                'judge': f"本次比较详细结果将超过 {len(sorted_detail)} 行, 为防止Excel崩溃，详细结果不予输出，请参考简略结果。",
                'cos': "", 'pic': "", 'jac': "", 'simhash': "", 'ngram': "", 'left': "", 'weight_str': "", 'right': "", 'weight_val': 0
            }]
            
        final_brief = []
        for l_path, res_list in brief_results.items():
            max_res = sorted(res_list, key=lambda x: x['weight_val'], reverse=True)[0]
            final_brief.append(max_res)
        final_brief.sort(key=lambda x: os.path.basename(x['left']))
        
        # Strip absolute paths for final output
        for res in sorted_detail:
            if 'left' in res and res['left']: res['left'] = os.path.basename(res['left'])
            if 'right' in res and res['right']: res['right'] = os.path.basename(res['right'])
            
        for res in final_brief:
            if 'left' in res and res['left']: res['left'] = os.path.basename(res['left'])
            if 'right' in res and res['right']: res['right'] = os.path.basename(res['right'])
            
        plagiarism_list = sorted([{'docName': os.path.basename(p)} for p in plagiarism_set], key=lambda x: x['docName'])
        
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        excel_name = f"查重结果_{timestamp}.xlsx"
        excel_path = os.path.join(path, excel_name)
        
        ExcelReporter.write_excel(excel_path, sorted_detail, final_brief, plagiarism_list)
        
        end_time = time.time()
        self.log(f"所有文档相似度计算完成，共耗时: {int(end_time - start_time)}s")
        self.log(f"结果已存入: {excel_path}")
