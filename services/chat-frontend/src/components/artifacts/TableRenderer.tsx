import React from 'react';
import { TableArtifact } from '@/types/chat';

interface TableRendererProps {
  artifact: TableArtifact;
}

export const TableRenderer: React.FC<TableRendererProps> = ({ artifact }) => {
  const { headers, rows } = artifact.content;

  return (
    <div className="table-renderer overflow-auto">
      <table className="artifact-table w-full border-collapse">
        <thead>
          <tr className="bg-gray-100">
            {headers.map((header, index) => (
              <th key={index} className="border border-gray-300 px-4 py-2 text-left font-semibold">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex} className="hover:bg-gray-50">
              {row.map((cell, cellIndex) => (
                <td key={cellIndex} className="border border-gray-300 px-4 py-2">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

