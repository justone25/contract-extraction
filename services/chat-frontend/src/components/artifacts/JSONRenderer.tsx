import React, { useState } from 'react';
import { JSONArtifact } from '@/types/chat';

interface JSONRendererProps {
  artifact: JSONArtifact;
}

export const JSONRenderer: React.FC<JSONRendererProps> = ({ artifact }) => {
  const [expanded, setExpanded] = useState(true);

  const handleCopy = () => {
    navigator.clipboard.writeText(JSON.stringify(artifact.content, null, 2));
  };

  return (
    <div className="json-renderer">
      <div className="json-header flex justify-between items-center mb-2">
        <button
          className="px-2 py-1 text-sm hover:bg-gray-100 rounded"
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? '▼' : '▶'} 展开/折叠
        </button>
        <button
          className="px-2 py-1 text-sm hover:bg-gray-100 rounded"
          onClick={handleCopy}
        >
          📋 复制
        </button>
      </div>
      {expanded && (
        <pre className="json-content bg-gray-50 p-4 rounded overflow-auto">
          <code>{JSON.stringify(artifact.content, null, 2)}</code>
        </pre>
      )}
    </div>
  );
};

