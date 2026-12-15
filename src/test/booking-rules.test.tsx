import { render, screen, act } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { BookingProvider, useBooking, type BookingData } from '@/contexts/BookingContext';
import { ReservationDraftGuard } from '@/components/booking/ReservationDraftGuard';
import { calculateRentalDays } from '@/utils/rentalDuration';
import { buildLogisticsQuote, CARBONUS_OFFICE } from '@/lib/logisticsPricing';

vi.mock('@/hooks/use-translations', () => ({ useTranslations: () => ({ language: 'lt' }) }));
const draft: BookingData = { carId: '7', carName: 'Citroën SpaceTourer', startDate: '2027-03-10', endDate: '2027-03-13', pickupTime: '10:00', returnTime: '10:00', rentalDays: 3, basePrice: 270, depositAmount: 400, services: [] };
let booking: ReturnType<typeof useBooking>;
function Probe() { booking = useBooking(); return <div>{booking.bookingData?.carName || 'No draft'} / {booking.getTotalPrice().toFixed(2)}</div>; }

it.each([
 ['2027-03-10','10:00','2027-03-11','10:00',1],
 ['2027-03-10','10:00','2027-03-11','10:01',2],
 ['2027-03-10','10:00','2027-03-13','10:00',3],
 ['2027-03-10','10:00','2027-03-13','10:01',4],
 ['2027-03-10','11:00','2027-03-11','10:00',1],
])('24h pricing %s %s to %s %s = %i', (s, st, e, et, days) => {
 expect(calculateRentalDays(s, st, e, et)).toBe(days);
});

it.each(['{broken', 'null', '{}', JSON.stringify({...draft, rentalDays: 0}), JSON.stringify({...draft, services: null}), JSON.stringify({...draft, startDate: 'invalid'})])('a damaged draft does not crash the website: %s', saved => {
 localStorage.setItem('bookingData', saved); render(<BookingProvider><Probe /></BookingProvider>);
 expect(screen.getByText('No draft / 0.00')).toBeInTheDocument();
});
it('deposit is excluded; daily extras, one-time extras and logistics are added once and survive reload', () => {
 localStorage.setItem('bookingData', JSON.stringify(draft));
 const first = render(<BookingProvider><Probe /></BookingProvider>);
 expect(booking.getTotalPrice()).toBe(270);
 act(() => booking.setBookingData({...draft, delivery: {fee: 416, deliveryFee: 208, collectionFee: 208}}));
 act(() => booking.toggleService({id: 'additional-driver', title: 'driver', description: '', price: 4.01, unit: 'perDay'}));
 act(() => booking.toggleService({id: 'roadside-assistance', title: 'assistance', description: '', price: 15, unit: 'oneTime'}));
 act(() => booking.updateInsurance({id: 'ldw-with-liability', title: 'insurance', description: '', pricePerDay: 10, excess: 500}));
 expect(booking.getTotalPrice()).toBeCloseTo(743.03);
 first.unmount(); render(<BookingProvider><Probe /></BookingProvider>);
 expect(booking.getTotalPrice()).toBeCloseTo(743.03);
 act(() => booking.toggleService({id: 'roadside-assistance', title: 'assistance', description: '', price: 15, unit: 'oneTime'}));
 expect(booking.getTotalPrice()).toBeCloseTo(728.03);
});

it.each(['7', '6'])('the URL can display only its own draft (%s)', carId => {
 localStorage.setItem('bookingData', JSON.stringify(draft));
 render(<BookingProvider><MemoryRouter initialEntries={[`/rezervacija/${carId}/paslaugos`]}><Routes><Route element={<ReservationDraftGuard />}><Route path="/rezervacija/:carId/paslaugos" element={<div>Options</div>} /></Route><Route path="/automobiliai" element={<div>Fleet</div>} /></Routes></MemoryRouter></BookingProvider>);
 expect(screen.getByText(carId === '7' ? 'Options' : 'Fleet')).toBeInTheDocument();
});
const vilnius = {...CARBONUS_OFFICE, placeName:'Vilnius', city:'Vilnius', address:'Vilnius, Lietuva'};
it('logistics has two independent legs and is not capped at 200 euros', () => {
 const quote = buildLogisticsQuote({pickupType:'other', returnType:'same_location', deliveryLocation:vilnius, returnLocation:null, deliveryDistanceKm:130, returnDistanceKm:null});
 expect(quote.deliveryPrice).toBe(208); expect(quote.returnPrice).toBe(208); expect(quote.totalLogisticsPrice).toBe(416);
});
it('returning to the office does not charge collection', () => {
 const quote = buildLogisticsQuote({pickupType:'other', returnType:'office', deliveryLocation:vilnius, returnLocation:null, deliveryDistanceKm:130, returnDistanceKm:null});
 expect(quote.totalLogisticsPrice).toBe(208);
});
it('office pickup and return are free', () => {
 const quote = buildLogisticsQuote({pickupType:'office', returnType:'office', deliveryLocation:null, returnLocation:null, deliveryDistanceKm:null, returnDistanceKm:null});
 expect(quote.totalLogisticsPrice).toBe(0);
});
