import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { importApi } from '../services/api';
import { Upload, Trash2, RefreshCw, PlayCircle, FileText } from 'lucide-react';

interface Source {
  source: string;
  count: number;
}

interface Strategy {
  strategies: string[];
  default: string;
  description: Record<string, string>;
}

const QuestionBank: React.FC = () => {
  const [sources, setSources] = useState<Source[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [subject, setSubject] = useState('基础知识');
  // PDF 导入状态
  const [pdfUploading, setPdfUploading] = useState(false);
  const [pdfStrategy, setPdfStrategy] = useState('llm');
  const [strategies, setStrategies] = useState<Strategy | null>(null);
  const [showCustomTemplate, setShowCustomTemplate] = useState(false);
  const [customTemplate, setCustomTemplate] = useState({
    question_pattern: '',
    option_pattern: '',
    answer_pattern: '',
    question_type: '单选',
  });

  useEffect(() => {
    loadSources();
    loadStrategies();
  }, []);

  const loadSources = async () => {
    setLoading(true);
    try {
      const response = await importApi.sources();
      setSources(response.data);
    } catch (error) {
      console.error('加载题库列表失败:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadStrategies = async () => {
    try {
      const response = await importApi.strategies();
      setStrategies(response.data);
    } catch (error) {
      console.error('加载策略列表失败:', error);
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setUploading(true);
    try {
      const response = await importApi.docx(file, subject);
      alert(`导入成功！共添加 ${response.data.added} 道题目`);
      loadSources();
    } catch (error) {
      console.error('导入失败:', error);
      alert('导入失败，请检查文件格式');
    } finally {
      setUploading(false);
      event.target.value = '';
    }
  };

  const handlePdfUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setPdfUploading(true);
    try {
      const template = pdfStrategy === 'custom' && showCustomTemplate ? customTemplate : undefined;
      const response = await importApi.pdf(file, subject, pdfStrategy, undefined, template);
      if (response.data.total_parsed === 0) {
        alert('未解析出题目，请检查 PDF 内容或尝试其他解析策略');
      } else {
        alert(`导入成功！解析 ${response.data.total_parsed} 题，新增 ${response.data.added} 题，跳过 ${response.data.skipped} 题`);
        loadSources();
      }
    } catch (error: any) {
      console.error('PDF导入失败:', error);
      let msg = '导入失败';
      if (error.response?.data?.detail) {
        msg = error.response.data.detail;
      } else if (error.response) {
        msg = `导入失败 (HTTP ${error.response.status}): ${JSON.stringify(error.response.data)}`;
      } else if (error.message) {
        msg = `${msg}: ${error.message}`;
      }
      alert(msg);
    } finally {
      setPdfUploading(false);
      event.target.value = '';
    }
  };

  const handleDeleteSource = async (sourceName: string) => {
    if (!confirm(`确定要删除 "${sourceName}" 的所有题目吗？`)) return;

    try {
      await importApi.deleteSource(sourceName);
      loadSources();
    } catch (error) {
      console.error('删除失败:', error);
      alert('删除失败');
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900">题库管理</h1>

      {/* DOCX 导入区域 */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-medium mb-4">导入 DOCX 题库</h2>

        <div className="flex items-center gap-4 mb-4">
          <label className="text-sm text-gray-600">科目：</label>
          <select
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            className="px-3 py-2 border rounded-lg"
          >
            <option value="基础知识">基础知识</option>
            <option value="法律法规">法律法规</option>
          </select>
        </div>

        <label className="flex items-center justify-center gap-2 px-4 py-6 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-blue-400 transition-colors">
          {uploading ? (
            <span className="flex items-center gap-2">
              <RefreshCw className="w-5 h-5 animate-spin" />
              导入中...
            </span>
          ) : (
            <span className="flex items-center gap-2">
              <Upload className="w-5 h-5" />
              点击上传 DOCX 文件
            </span>
          )}
          <input
            type="file"
            accept=".docx"
            onChange={handleFileUpload}
            disabled={uploading}
            className="hidden"
          />
        </label>
      </div>

      {/* PDF 导入区域 */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-medium mb-4 flex items-center gap-2">
          <FileText className="w-5 h-5" />
          导入 PDF 题库
        </h2>

        <div className="space-y-4">
          {/* 科目选择 */}
          <div className="flex items-center gap-4">
            <label className="text-sm text-gray-600">科目：</label>
            <select
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              className="px-3 py-2 border rounded-lg"
            >
              <option value="基础知识">基础知识</option>
              <option value="法律法规">法律法规</option>
            </select>
          </div>

          {/* 策略选择 */}
          <div className="flex items-center gap-4">
            <label className="text-sm text-gray-600">解析策略：</label>
            <select
              value={pdfStrategy}
              onChange={(e) => {
                setPdfStrategy(e.target.value);
                setShowCustomTemplate(e.target.value === 'custom');
              }}
              className="px-3 py-2 border rounded-lg"
            >
              {strategies?.strategies.map((s) => (
                <option key={s} value={s}>
                  {strategies.description[s] || s}
                </option>
              ))}
            </select>
          </div>

          {/* 自定义模板配置 */}
          {showCustomTemplate && (
            <div className="bg-gray-50 rounded-lg p-4 space-y-3">
              <h3 className="text-sm font-medium text-gray-700">自定义正则模板</h3>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-gray-500">题目匹配 (捕获题号和内容)</label>
                  <input
                    type="text"
                    value={customTemplate.question_pattern}
                    onChange={(e) => setCustomTemplate({ ...customTemplate, question_pattern: e.target.value })}
                    placeholder="(\\d+)[\\.、]\\s*(.+?)"
                    className="w-full px-2 py-1 border rounded text-sm"
                  />
                </div>
                <div>
                  <label className="text-xs text-gray-500">选项匹配 (捕获字母和内容)</label>
                  <input
                    type="text"
                    value={customTemplate.option_pattern}
                    onChange={(e) => setCustomTemplate({ ...customTemplate, option_pattern: e.target.value })}
                    placeholder="([A-D])[\\.、]\\s*(.+?)"
                    className="w-full px-2 py-1 border rounded text-sm"
                  />
                </div>
                <div>
                  <label className="text-xs text-gray-500">答案匹配</label>
                  <input
                    type="text"
                    value={customTemplate.answer_pattern}
                    onChange={(e) => setCustomTemplate({ ...customTemplate, answer_pattern: e.target.value })}
                    placeholder="正确答案[：:]\\s*([A-D]+)"
                    className="w-full px-2 py-1 border rounded text-sm"
                  />
                </div>
                <div>
                  <label className="text-xs text-gray-500">默认题型</label>
                  <select
                    value={customTemplate.question_type}
                    onChange={(e) => setCustomTemplate({ ...customTemplate, question_type: e.target.value })}
                    className="w-full px-2 py-1 border rounded text-sm"
                  >
                    <option value="单选">单选</option>
                    <option value="多选">多选</option>
                    <option value="判断">判断</option>
                  </select>
                </div>
              </div>
            </div>
          )}

          {/* PDF 上传 */}
          <label className="flex items-center justify-center gap-2 px-4 py-6 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-blue-400 transition-colors">
            {pdfUploading ? (
              <span className="flex items-center gap-2">
                <RefreshCw className="w-5 h-5 animate-spin" />
                解析中...
              </span>
            ) : (
              <span className="flex items-center gap-2">
                <Upload className="w-5 h-5" />
                点击上传 PDF 文件
              </span>
            )}
            <input
              type="file"
              accept=".pdf"
              onChange={handlePdfUpload}
              disabled={pdfUploading}
              className="hidden"
            />
          </label>
        </div>
      </div>

      {/* 已导入题库列表 */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-medium mb-4">已导入题库</h2>

        {loading ? (
          <div className="text-center py-4 text-gray-500">加载中...</div>
        ) : sources.length === 0 ? (
          <div className="text-center py-4 text-gray-500">暂无题库</div>
        ) : (
          <div className="space-y-2">
            {sources.map((s) => (
              <div
                key={s.source}
                className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
              >
                <div>
                  <div className="font-medium">{s.source}</div>
                  <div className="text-sm text-gray-500">{s.count} 道题目</div>
                </div>
                <div className="flex items-center gap-2">
                  <Link
                    to="/practice"
                    state={{ source: s.source }}
                    className="flex items-center gap-1 px-3 py-2 text-blue-600 hover:bg-blue-50 rounded-lg"
                  >
                    <PlayCircle className="w-4 h-4" />
                    开始练习
                  </Link>
                  <button
                    onClick={() => handleDeleteSource(s.source)}
                    className="p-2 text-red-500 hover:bg-red-50 rounded-lg"
                  >
                    <Trash2 className="w-5 h-5" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default QuestionBank;