import React from 'react';
import { Artifact, HTMLArtifact, JSONArtifact, TableArtifact } from '@/types/chat';
import { HTMLRenderer } from '../artifacts/HTMLRenderer';
import { JSONRenderer } from '../artifacts/JSONRenderer';
import { TableRenderer } from '../artifacts/TableRenderer';

interface ArtifactsPanelProps {
  artifacts: Artifact[];
  activeArtifactId: string | null;
  onSelectArtifact: (id: string) => void;
  onClose?: () => void;
}

export const ArtifactsPanel: React.FC<ArtifactsPanelProps> = ({
  artifacts,
  activeArtifactId,
  onSelectArtifact,
  onClose
}) => {
  const activeArtifact = artifacts.find(a => a.id === activeArtifactId);

  const renderArtifact = (artifact: Artifact) => {
    switch (artifact.type) {
      case 'html':
        return <HTMLRenderer artifact={artifact as HTMLArtifact} />;
      case 'json':
        return <JSONRenderer artifact={artifact as JSONArtifact} />;
      case 'table':
        return <TableRenderer artifact={artifact as TableArtifact} />;
      case 'text':
        return (
          <div className="text-renderer p-4 whitespace-pre-wrap">
            {artifact.content}
          </div>
        );
      default:
        return <div>Unsupported artifact type: {artifact.type}</div>;
    }
  };

  return (
    <div className="artifacts-panel w-full h-full flex flex-col border-l border-gray-200 bg-white">
      {/* 头部 */}
      <div className="artifacts-header flex justify-between items-center p-4 border-b border-gray-200">
        <h3 className="font-semibold">Artifacts</h3>
        {onClose && (
          <button
            className="close-btn p-1 hover:bg-gray-100 rounded"
            onClick={onClose}
          >
            ✕
          </button>
        )}
      </div>

      {/* Artifacts 列表（如果有多个） */}
      {artifacts.length > 1 && (
        <div className="artifacts-tabs flex border-b border-gray-200 overflow-x-auto">
          {artifacts.map(artifact => (
            <button
              key={artifact.id}
              className={`artifact-tab px-4 py-2 border-b-2 ${
                activeArtifactId === artifact.id
                  ? 'border-accent text-accent'
                  : 'border-transparent hover:bg-gray-50'
              }`}
              onClick={() => onSelectArtifact(artifact.id)}
            >
              {artifact.title}
            </button>
          ))}
        </div>
      )}

      {/* Artifact 内容 */}
      {activeArtifact ? (
        <div className="artifact-content flex-1 overflow-auto p-4">
          {renderArtifact(activeArtifact)}
        </div>
      ) : (
        <div className="artifacts-empty flex-1 flex flex-col items-center justify-center text-gray-500 p-8">
          <p className="text-lg mb-2">暂无 Artifacts</p>
          <p className="text-sm text-center">
            当 Agent 生成报告或结果时，会显示在这里
          </p>
        </div>
      )}
    </div>
  );
};

