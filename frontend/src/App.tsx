import { AuthProvider } from '@/contexts/AuthContext';
import { NetworkOfflineProvider } from '@/contexts/NetworkOfflineContext';
import { NotificationProvider } from '@/contexts/NotificationContext';
import { GeeniProvider } from '@/contexts/GeeniContext';
import { AppRouter } from '@/routes/AppRouter';

export function App() {
  return (
    <NetworkOfflineProvider>
      <AuthProvider>
        <NotificationProvider>
          <GeeniProvider>
            <AppRouter />
          </GeeniProvider>
        </NotificationProvider>
      </AuthProvider>
    </NetworkOfflineProvider>
  );
}

export default App;
