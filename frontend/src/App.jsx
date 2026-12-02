import { BrowserRouter, Link, Navigate, Outlet, Route, Routes, useLocation } from "react-router-dom";

import { Empty, ErrorMessage, Loading } from "./components/Feedback";
import { AuthProvider, useAuth } from "./context/AuthContext";
import AppLayout from "./layouts/AppLayout";
import AuthPage from "./pages/AuthPage";
import Dashboard from "./pages/Dashboard";
import ProjectDetails from "./pages/ProjectDetails";
import Projects from "./pages/Projects";
import TaskDetails from "./pages/TaskDetails";

function SessionGate({ guest = false }) {
  const session = useAuth();
  const location = useLocation();
  if (session.checkingSession || session.sessionError) {
    return (
      <main className="mx-auto grid max-w-lg gap-3 px-4 py-16">
        {session.checkingSession && <Loading label="Checking your session…" />}
        <ErrorMessage message={session.sessionError} retry={session.retrySession} />
        {session.sessionError && <button className="button button-secondary justify-self-start" onClick={session.clearSession}>Return to sign in</button>}
      </main>
    );
  }
  if (guest && session.user) {
    return <Navigate to={location.state?.from || "/"} replace />;
  }
  if (!guest && !session.user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  return <Outlet />;
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<SessionGate guest />}>
            <Route path="/login" element={<AuthPage key="login" />} />
            <Route path="/register" element={<AuthPage key="register" register />} />
          </Route>
          <Route element={<SessionGate />}>
            <Route element={<AppLayout />}>
              <Route index element={<Dashboard />} />
              <Route path="projects" element={<Projects />} />
              <Route path="projects/:projectId" element={<ProjectDetails />} />
              <Route path="tasks/:taskId" element={<TaskDetails />} />
              <Route path="*" element={<Empty title="Page not found" action={<Link className="button button-secondary" to="/">Return to dashboard</Link>} />} />
            </Route>
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
