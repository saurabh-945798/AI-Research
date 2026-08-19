import { User, Bot } from "lucide-react";
import AnswerRenderer from "./AnswerRenderer";
import SourceList from "./SourceList";
import { Globe, BookOpen } from "lucide-react";

export default function ConversationMessage({ message }) {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}
      role="article"
      aria-label={isUser ? "Your message" : "Research response"}
    >
      {!isUser && (
        <div className="w-8 h-8 rounded-full bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center shrink-0 mt-1">
          <Bot className="w-4 h-4 text-indigo-400" />
        </div>
      )}

      <div
        className={`max-w-[85%] rounded-xl p-4 ${
          isUser
            ? "bg-indigo-600/15 border border-indigo-500/20"
            : "bg-gray-900/60 border border-gray-800"
        }`}
      >
        {isUser ? (
          <p className="text-sm text-gray-200 leading-relaxed whitespace-pre-wrap">
            {message.content}
          </p>
        ) : (
          <>
            {message.answer ? (
              <AnswerRenderer answer={message.answer} />
            ) : (
              <p className="text-sm text-gray-400 italic">No response generated.</p>
            )}
            <SourceList sources={message.sources || []} />
            {message.sources && message.sources.length > 0 && (
              <div className="mt-3 flex items-center gap-1.5 text-xs text-gray-600">
                {message.usedWebSearch ? (
                  <>
                    <Globe className="w-3 h-3" />
                    Web research used
                  </>
                ) : (
                  <>
                    <BookOpen className="w-3 h-3" />
                    Answered from general knowledge
                  </>
                )}
              </div>
            )}
          </>
        )}
      </div>

      {isUser && (
        <div className="w-8 h-8 rounded-full bg-gray-800 border border-gray-700 flex items-center justify-center shrink-0 mt-1">
          <User className="w-4 h-4 text-gray-400" />
        </div>
      )}
    </div>
  );
}
