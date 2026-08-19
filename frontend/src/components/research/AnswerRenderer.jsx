import Markdown from "react-markdown";

export default function AnswerRenderer({ answer }) {
  return (
    <div className="prose prose-invert prose-sm max-w-none prose-headings:text-gray-100 prose-p:text-gray-300 prose-li:text-gray-300 prose-strong:text-gray-100 prose-code:text-indigo-300 prose-code:text-xs prose-code:bg-gray-800 prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded prose-pre:bg-gray-900 prose-pre:border prose-pre:border-gray-800 prose-a:text-indigo-400 hover:prose-a:text-indigo-300">
      <Markdown>{answer}</Markdown>
    </div>
  );
}
