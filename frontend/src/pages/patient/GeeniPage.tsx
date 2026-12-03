import { GeeniChatCore } from '@/components/geeni/GeeniAssistantPanel';

export function GeeniPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-extrabold text-navy-900">Geeni AI Assistant</h1>
        <p className="text-sm text-slate-600">
          Communicate in English, Hindi, or Kannada via text or voice. Connected directly to the
          backend AI service.
        </p>
      </div>
      <div className="h-[calc(100vh-14rem)] min-h-[500px]">
        <GeeniChatCore />
      </div>
    </div>
  );
}
