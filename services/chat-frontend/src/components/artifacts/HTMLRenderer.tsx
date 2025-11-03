import React, { useEffect, useRef } from 'react';
import { HTMLArtifact } from '@/types/chat';

interface HTMLRendererProps {
  artifact: HTMLArtifact;
}

export const HTMLRenderer: React.FC<HTMLRendererProps> = ({ artifact }) => {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const container = containerRef.current;
    container.innerHTML = '';

    // 创建 iframe 用于安全渲染 HTML
    const iframe = document.createElement('iframe');
    iframe.style.width = '100%';
    iframe.style.height = '100%';
    iframe.style.border = 'none';
    iframe.sandbox.add('allow-same-origin');
    iframe.sandbox.add('allow-scripts');

    iframe.onload = () => {
      const doc = iframe.contentDocument;
      if (doc) {
        doc.open();
        doc.write(`
          <!DOCTYPE html>
          <html>
            <head>
              <meta charset="UTF-8">
              <meta name="viewport" content="width=device-width, initial-scale=1.0">
              ${artifact.styles ? `<style>${artifact.styles}</style>` : ''}
              <style>
                body {
                  margin: 0;
                  padding: 20px;
                  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                }
              </style>
            </head>
            <body>
              ${artifact.content}
              ${artifact.scripts ? `<script>${artifact.scripts}</script>` : ''}
            </body>
          </html>
        `);
        doc.close();
      }
    };

    container.appendChild(iframe);

    return () => {
      container.innerHTML = '';
    };
  }, [artifact]);

  return (
    <div className="html-renderer w-full h-full" ref={containerRef} />
  );
};

