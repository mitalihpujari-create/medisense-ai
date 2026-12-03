import { BrowserRouter, Navigate, Outlet, Route, Routes } from 'react-router-dom';
import { PublicLayout } from '@/layouts/PublicLayout';
import { PortalLayout } from '@/layouts/PortalLayout';
import { ProtectedRoute } from '@/routes/ProtectedRoute';
import { PersistentGeeniDrawer } from '@/components/geeni/GeeniAssistantPanel';

// Public & Auth Pages
import { HomePage } from '@/pages/public/HomePage';
import { AboutPage } from '@/pages/public/AboutPage';
import { FeaturesPage } from '@/pages/public/FeaturesPage';
import { HowItWorksPage } from '@/pages/public/HowItWorksPage';
import { ServicesPage } from '@/pages/public/ServicesPage';
import { ContactPage } from '@/pages/public/ContactPage';
import { LoginPage } from '@/pages/auth/LoginPage';
import { RegisterPage } from '@/pages/auth/RegisterPage';
import { UnauthorizedPage } from '@/pages/auth/UnauthorizedPage';

// Patient Portal Pages
import { PatientOverviewPage } from '@/pages/patient/PatientOverviewPage';
import { GeeniPage } from '@/pages/patient/GeeniPage';
import { SymptomCheckerPage } from '@/pages/patient/SymptomCheckerPage';
import { TriageHistoryPage } from '@/pages/patient/TriageHistoryPage';
import { MedicalReportsPage } from '@/pages/patient/MedicalReportsPage';
import { HealthRecordsPage } from '@/pages/patient/HealthRecordsPage';
import { HealthTimelinePage } from '@/pages/patient/HealthTimelinePage';
import { FacilityDiscoveryPage } from '@/pages/patient/FacilityDiscoveryPage';
import { DoctorConnectPage } from '@/pages/patient/DoctorConnectPage';
import { AppointmentsPage } from '@/pages/patient/AppointmentsPage';
import { PharmacyOrdersPage } from '@/pages/patient/PharmacyOrdersPage';
import { RemindersPage } from '@/pages/patient/RemindersPage';
import { EmergencyCardPage } from '@/pages/patient/EmergencyCardPage';
import { ProfileSettingsPage } from '@/pages/patient/ProfileSettingsPage';

// Doctor Portal Pages
import {
  DoctorAuthorizedRecordsPage,
  DoctorConsultationPage,
  DoctorDashboardPage,
  DoctorFollowUpsPage,
  DoctorQueuePage,
  DoctorSchedulePage,
} from '@/pages/doctor/DoctorPortalPages';

// Receptionist / Staff Portal Pages
import {
  StaffAIHandoffPage,
  StaffAppointmentsQueuePage,
  StaffDashboardPage,
} from '@/pages/staff/StaffPortalPages';

// Pharmacy Portal Pages
import { PharmacyPortalPage } from '@/pages/pharmacy/PharmacyPortalPages';

// Admin Portal Pages
import {
  AdminAuditLogsPage,
  AdminDashboardPage,
  AdminFacilitiesPage,
  AdminFeedbackPage,
  AdminUsersPage,
} from '@/pages/admin/AdminPortalPages';

function PatientShellWithGeeni() {
  return (
    <>
      <Outlet />
      <PersistentGeeniDrawer />
    </>
  );
}

export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Public Website */}
        <Route element={<PublicLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/features" element={<FeaturesPage />} />
          <Route path="/how-it-works" element={<HowItWorksPage />} />
          <Route path="/services" element={<ServicesPage />} />
          <Route path="/contact" element={<ContactPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>

        <Route path="/unauthorized" element={<UnauthorizedPage />} />

        {/* Patient Portal */}
        <Route element={<ProtectedRoute allowedRoles={['patient']} />}>
          <Route element={<PortalLayout />}>
            <Route element={<PatientShellWithGeeni />}>
              <Route path="/patient" element={<Navigate to="/patient/overview" replace />} />
              <Route path="/patient/overview" element={<PatientOverviewPage />} />
              <Route path="/patient/geeni" element={<GeeniPage />} />
              <Route path="/patient/symptom-checker" element={<SymptomCheckerPage />} />
              <Route path="/patient/triage" element={<TriageHistoryPage />} />
              <Route path="/patient/reports" element={<MedicalReportsPage />} />
              <Route path="/patient/records" element={<HealthRecordsPage />} />
              <Route path="/patient/timeline" element={<HealthTimelinePage />} />
              <Route
                path="/patient/hospitals"
                element={<FacilityDiscoveryPage key="hospital" defaultType="hospital" />}
              />
              <Route
                path="/patient/medical-stores"
                element={<FacilityDiscoveryPage key="pharmacy" defaultType="pharmacy" />}
              />
              <Route path="/patient/doctor-connect" element={<DoctorConnectPage />} />
              <Route path="/patient/appointments" element={<AppointmentsPage />} />
              <Route path="/patient/pharmacy-orders" element={<PharmacyOrdersPage />} />
              <Route path="/patient/reminders" element={<RemindersPage />} />
              <Route path="/patient/emergency-card" element={<EmergencyCardPage />} />
              <Route path="/patient/profile" element={<ProfileSettingsPage />} />
            </Route>
          </Route>
        </Route>

        {/* Doctor Portal */}
        <Route element={<ProtectedRoute allowedRoles={['doctor']} />}>
          <Route element={<PortalLayout />}>
            <Route path="/doctor" element={<Navigate to="/doctor/dashboard" replace />} />
            <Route path="/doctor/dashboard" element={<DoctorDashboardPage />} />
            <Route path="/doctor/schedule" element={<DoctorSchedulePage />} />
            <Route path="/doctor/queue" element={<DoctorQueuePage />} />
            <Route path="/doctor/records" element={<DoctorAuthorizedRecordsPage />} />
            <Route path="/doctor/consultation" element={<DoctorConsultationPage />} />
            <Route path="/doctor/follow-ups" element={<DoctorFollowUpsPage />} />
          </Route>
        </Route>

        {/* Receptionist / Staff Portal */}
        <Route element={<ProtectedRoute allowedRoles={['staff']} />}>
          <Route element={<PortalLayout />}>
            <Route path="/staff" element={<Navigate to="/staff/dashboard" replace />} />
            <Route path="/staff/dashboard" element={<StaffDashboardPage />} />
            <Route
              path="/staff/appointments"
              element={<StaffAppointmentsQueuePage key="search" mode="search" />}
            />
            <Route
              path="/staff/queue"
              element={<StaffAppointmentsQueuePage key="queue" mode="queue" />}
            />
            <Route
              path="/staff/billing-reports"
              element={<StaffAppointmentsQueuePage key="billing" mode="billing" />}
            />
            <Route path="/staff/ai-handoff" element={<StaffAIHandoffPage />} />
          </Route>
        </Route>

        {/* Pharmacy Staff Portal */}
        <Route element={<ProtectedRoute allowedRoles={['pharmacy']} />}>
          <Route element={<PortalLayout />}>
            <Route path="/pharmacy" element={<Navigate to="/pharmacy/dashboard" replace />} />
            <Route path="/pharmacy/dashboard" element={<PharmacyPortalPage />} />
            <Route path="/pharmacy/orders" element={<PharmacyPortalPage />} />
            <Route
              path="/pharmacy/prescriptions"
              element={<PharmacyPortalPage filterReviewOnly />}
            />
          </Route>
        </Route>

        {/* Admin Portal */}
        <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
          <Route element={<PortalLayout />}>
            <Route path="/admin" element={<Navigate to="/admin/dashboard" replace />} />
            <Route path="/admin/dashboard" element={<AdminDashboardPage />} />
            <Route path="/admin/users" element={<AdminUsersPage />} />
            <Route path="/admin/facilities" element={<AdminFacilitiesPage />} />
            <Route path="/admin/analytics" element={<AdminDashboardPage />} />
            <Route path="/admin/feedback" element={<AdminFeedbackPage />} />
            <Route path="/admin/audit-logs" element={<AdminAuditLogsPage />} />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
