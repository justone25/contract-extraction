import React, { useState } from 'react';
import { FileInfo } from '@/types/chat';

interface FilePreviewCardProps {
  file: FileInfo;
  onRemove: (fileId: string) => void;
}

export const FilePreviewCard: React.FC<FilePreviewCardProps> = ({ file, onRemove }) => {
  const [showPreview, setShowPreview] = useState(false);

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return '';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const renderStatus = () => {
    switch (file.uploadStatus) {
      case 'uploading':
        return (
          <div className="flex items-center gap-2 text-blue-600">
            <svg className="animate-spin h-4 w-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            <span className="text-xs">处理中...</span>
          </div>
        );
      case 'success':
        return (
          <div className="flex items-center gap-2 text-green-600">
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
            <span className="text-xs">处理成功</span>
          </div>
        );
      case 'error':
        return (
          <div className="flex items-center gap-2 text-red-600">
            <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
            <span className="text-xs">处理失败</span>
          </div>
        );
      default:
        return null;
    }
  };

  return (
    <div className="relative">
      <div 
        className={`file-preview-card flex items-center gap-2 px-2 py-1 rounded text-sm transition-all ${
          file.uploadStatus === 'error' 
            ? 'bg-gray-300 opacity-60' 
            : file.uploadStatus === 'success'
            ? 'bg-green-50 border border-green-200'
            : 'bg-gray-100'
        }`}
      >
        <span className="flex-1 truncate">📎 {file.name}</span>
        {file.size && (
          <span className="text-xs text-gray-500">{formatFileSize(file.size)}</span>
        )}
        {renderStatus()}
        {file.uploadStatus === 'success' && (
          <button
            className="text-blue-600 hover:text-blue-800 text-xs"
            onClick={() => setShowPreview(!showPreview)}
            title="查看详情"
          >
            {showPreview ? '收起' : '详情'}
          </button>
        )}
        <button
          className="text-gray-500 hover:text-gray-700"
          onClick={() => onRemove(file.id)}
          title="移除"
        >
          ✕
        </button>
      </div>

      {/* 成功时的文件概览小窗口 */}
      {file.uploadStatus === 'success' && showPreview && file.documentInfo && (
        <div className="absolute bottom-full left-0 mb-2 w-80 bg-white border border-gray-200 rounded-lg shadow-lg p-4 z-10">
          <div className="text-sm">
            <div className="font-semibold mb-2">文件处理信息</div>
            <div className="space-y-1 text-xs text-gray-600">
              <div><span className="font-medium">文档ID:</span> {file.documentInfo.document_id}</div>
              <div><span className="font-medium">业务编号:</span> {file.documentInfo.business_id}</div>
              <div><span className="font-medium">合同类型:</span> {file.documentInfo.contract_type}</div>
              <div><span className="font-medium">状态:</span> {file.documentInfo.status}</div>
              {file.documentInfo.content_text && (
                <div className="mt-2">
                  <div className="font-medium mb-1">内容预览:</div>
                  <div className="max-h-32 overflow-y-auto text-xs bg-gray-50 p-2 rounded border">
                    {file.documentInfo.content_text.substring(0, 200)}
                    {file.documentInfo.content_text.length > 200 && '...'}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* 失败时的灰色遮罩层 */}
      {file.uploadStatus === 'error' && (
        <div className="absolute inset-0 bg-gray-400 bg-opacity-50 rounded flex items-center justify-center z-10">
          <div className="text-xs text-white font-medium text-center px-2">
            {file.uploadError || '处理失败'}
          </div>
        </div>
      )}
    </div>
  );
};

