import { Navigate, Outlet, useParams } from 'react-router-dom';
import { useBooking } from '@/contexts/BookingContext';
import { useTranslations } from '@/hooks/use-translations';
import { getRoute } from '@/utils/routes';

/** Never display or submit another car's saved draft through this URL. */
export function ReservationDraftGuard() {
  const { carId } = useParams();
  const { bookingData } = useBooking();
  const { language } = useTranslations();
  if (!bookingData || bookingData.carId !== carId) {
    return <Navigate to={getRoute('cars', language)} replace />;
  }
  return <Outlet />;
}