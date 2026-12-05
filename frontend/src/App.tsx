import { BottomNav, Header } from './components/Layout'
import { useApp } from './lib/app'
import { AdminPage, AdminStadiumForm } from './pages/AdminPage'
import { BookingsPage } from './pages/BookingsPage'
import { BonusPage } from './pages/BonusPage'
import { BookPage } from './pages/BookPage'
import { HomePage } from './pages/HomePage'
import { OwnerPage } from './pages/OwnerPage'
import { ProfilePage } from './pages/ProfilePage'
import { StadiumPage } from './pages/StadiumPage'

function Screen() {
  const { route } = useApp()
  switch (route.name) {
    case 'home':
      return <HomePage />
    case 'bonus':
      return <BonusPage />
    case 'bookings':
      return <BookingsPage />
    case 'profile':
      return <ProfilePage />
    case 'stadium':
      return <StadiumPage key={route.id} id={route.id} />
    case 'book':
      return <BookPage key={route.id} id={route.id} />
    case 'owner':
      return <OwnerPage />
    case 'admin':
      return <AdminPage />
    case 'adminEdit':
      return <AdminStadiumForm key={route.id ?? 'new'} id={route.id} />
  }
}

export default function App() {
  return (
    <div className="min-h-screen">
      <Header />
      <Screen />
      <BottomNav />
    </div>
  )
}
