/// Local prototype data for the UI/UX milestone.
///
/// IMPORTANT: This is clearly-labelled demonstration content only.
/// - No backend / no database / no network calls.
/// - No official schedules, fares, availability, live GPS, or real tickets.
/// - Records are easy to replace with real API repositories later.
class DemoData {
  DemoData._();

  static const List<DemoStop> stops = [
    DemoStop(
      id: 'STP-PUNE-SWARGATE',
      name: 'Pune Swargate',
      nameMr: 'पुणे स्वारगेट',
      district: 'Pune',
      taluka: 'Pune City',
      type: 'Bus Stand',
      latitude: 18.5018,
      longitude: 73.8636,
      coordinateStatus: 'demo_coordinate',
      routes: ['RTE-PUN-MUM', 'RTE-PUN-SAT', 'RTE-PUN-KOL'],
    ),
    DemoStop(
      id: 'STP-MUM-DADAR',
      name: 'Mumbai Dadar',
      nameMr: 'मुंबई दादर',
      district: 'Mumbai',
      taluka: 'Mumbai',
      type: 'Bus Stand',
      latitude: 19.0178,
      longitude: 72.8478,
      coordinateStatus: 'demo_coordinate',
      routes: ['RTE-PUN-MUM', 'RTE-MUM-NSK'],
    ),
    DemoStop(
      id: 'STP-NASHIK-CBS',
      name: 'Nashik CBS',
      nameMr: 'नाशिक सीबीएस',
      district: 'Nashik',
      taluka: 'Nashik',
      type: 'Bus Stand',
      latitude: 19.9975,
      longitude: 73.7898,
      coordinateStatus: 'demo_coordinate',
      routes: ['RTE-MUM-NSK', 'RTE-NSK-AUR'],
    ),
    DemoStop(
      id: 'STP-AUR-CBS',
      name: 'Aurangabad CBS',
      nameMr: 'छत्रपती संभाजीनगर सीबीएस',
      district: 'Chhatrapati Sambhajinagar',
      taluka: 'Aurangabad',
      type: 'Bus Stand',
      latitude: 19.8762,
      longitude: 75.3433,
      coordinateStatus: 'demo_coordinate',
      routes: ['RTE-NSK-AUR', 'RTE-PUN-AUR'],
    ),
    DemoStop(
      id: 'STP-KOL-CBS',
      name: 'Kolhapur CBS',
      nameMr: 'कोल्हापूर सीबीएस',
      district: 'Kolhapur',
      taluka: 'Karvir',
      type: 'Bus Stand',
      latitude: 16.7050,
      longitude: 74.2433,
      coordinateStatus: 'demo_coordinate',
      routes: ['RTE-PUN-KOL'],
    ),
    DemoStop(
      id: 'STP-SATARA',
      name: 'Satara',
      nameMr: 'सातारा',
      district: 'Satara',
      taluka: 'Satara',
      type: 'Bus Stand',
      latitude: 17.6805,
      longitude: 74.0183,
      coordinateStatus: 'demo_coordinate',
      routes: ['RTE-PUN-SAT', 'RTE-PUN-KOL'],
    ),
    DemoStop(
      id: 'STP-NAGPUR',
      name: 'Nagpur CBS',
      nameMr: 'नागपूर सीबीएस',
      district: 'Nagpur',
      taluka: 'Nagpur',
      type: 'Bus Stand',
      latitude: 21.1458,
      longitude: 79.0882,
      coordinateStatus: 'demo_coordinate',
      routes: ['RTE-NAG-AMR'],
    ),
    DemoStop(
      id: 'STP-AMRAVATI',
      name: 'Amravati',
      nameMr: 'अमरावती',
      district: 'Amravati',
      taluka: 'Amravati',
      type: 'Bus Stand',
      coordinateStatus: 'not_recorded',
      routes: ['RTE-NAG-AMR'],
    ),
  ];

  static const List<DemoRoute> routes = [
    DemoRoute(
      id: 'RTE-PUN-MUM',
      name: 'Pune Swargate - Mumbai Dadar',
      origin: 'Pune Swargate',
      destination: 'Mumbai Dadar',
      originDistrict: 'Pune',
      destinationDistrict: 'Mumbai',
      type: 'Intercity',
      distanceKm: 150,
      estimatedDuration: 'Approx. 3-4 hrs (sample)',
      stops: ['Pune Swargate', 'Wakad', 'Lonavala', 'Panvel', 'Mumbai Dadar'],
      serviceCategory: 'Ordinary / Express (sample)',
    ),
    DemoRoute(
      id: 'RTE-PUN-SAT',
      name: 'Pune Swargate - Satara',
      origin: 'Pune Swargate',
      destination: 'Satara',
      originDistrict: 'Pune',
      destinationDistrict: 'Satara',
      type: 'Intercity',
      distanceKm: 112,
      estimatedDuration: 'Approx. 2.5-3 hrs (sample)',
      stops: ['Pune Swargate', 'Katraj', 'Shirwal', 'Satara'],
      serviceCategory: 'Ordinary (sample)',
    ),
    DemoRoute(
      id: 'RTE-PUN-KOL',
      name: 'Pune Swargate - Kolhapur CBS',
      origin: 'Pune Swargate',
      destination: 'Kolhapur CBS',
      originDistrict: 'Pune',
      destinationDistrict: 'Kolhapur',
      type: 'Intercity',
      distanceKm: 235,
      estimatedDuration: 'Approx. 4-5 hrs (sample)',
      stops: ['Pune Swargate', 'Satara', 'Karad', 'Kolhapur CBS'],
      serviceCategory: 'Express (sample)',
    ),
    DemoRoute(
      id: 'RTE-MUM-NSK',
      name: 'Mumbai Dadar - Nashik CBS',
      origin: 'Mumbai Dadar',
      destination: 'Nashik CBS',
      originDistrict: 'Mumbai',
      destinationDistrict: 'Nashik',
      type: 'Intercity',
      distanceKm: 166,
      estimatedDuration: 'Approx. 3.5-4 hrs (sample)',
      stops: ['Mumbai Dadar', 'Thane', 'Kasara', 'Nashik CBS'],
      serviceCategory: 'Ordinary / Express (sample)',
    ),
    DemoRoute(
      id: 'RTE-NSK-AUR',
      name: 'Nashik CBS - Aurangabad CBS',
      origin: 'Nashik CBS',
      destination: 'Aurangabad CBS',
      originDistrict: 'Nashik',
      destinationDistrict: 'Chhatrapati Sambhajinagar',
      type: 'Intercity',
      distanceKm: 185,
      estimatedDuration: 'Approx. 4 hrs (sample)',
      stops: ['Nashik CBS', 'Vaijapur', 'Aurangabad CBS'],
      serviceCategory: 'Ordinary (sample)',
    ),
    DemoRoute(
      id: 'RTE-PUN-AUR',
      name: 'Pune Swargate - Aurangabad CBS',
      origin: 'Pune Swargate',
      destination: 'Aurangabad CBS',
      originDistrict: 'Pune',
      destinationDistrict: 'Chhatrapati Sambhajinagar',
      type: 'Intercity',
      distanceKm: 235,
      estimatedDuration: 'Approx. 5 hrs (sample)',
      stops: ['Pune Swargate', 'Ahmednagar', 'Aurangabad CBS'],
      serviceCategory: 'Express (sample)',
    ),
    DemoRoute(
      id: 'RTE-NAG-AMR',
      name: 'Nagpur CBS - Amravati',
      origin: 'Nagpur CBS',
      destination: 'Amravati',
      originDistrict: 'Nagpur',
      destinationDistrict: 'Amravati',
      type: 'Intercity',
      distanceKm: 155,
      estimatedDuration: 'Approx. 3-3.5 hrs (sample)',
      stops: ['Nagpur CBS', 'Wardha', 'Amravati'],
      serviceCategory: 'Ordinary (sample)',
    ),
  ];

  static const List<DemoNotification> notifications = [
    DemoNotification(
      id: 'N1',
      title: 'Welcome to Smart MSRTC (Demo)',
      message:
          'This is a sample notification shown for UI/UX review. Real service announcements are not connected.',
      timeLabel: 'Just now (sample)',
      kind: 'info',
      unread: true,
    ),
    DemoNotification(
      id: 'N2',
      title: 'Journey planner preview',
      message:
          'Search results in this prototype use local demonstration records. Official schedules and fares are not shown.',
      timeLabel: 'Earlier (sample)',
      kind: 'update',
      unread: false,
    ),
  ];

  static const List<DemoTicket> tickets = [
    DemoTicket(
      id: 'DEMO-TKT-001',
      route: 'Pune Swargate → Mumbai Dadar',
      dateLabel: 'Sample date',
      passenger: 'Demo Passenger',
      status: 'Upcoming (demo)',
      seats: '1 seat (sample)',
      note: 'Demonstration record only — not a valid ticket.',
    ),
    DemoTicket(
      id: 'DEMO-TKT-000',
      route: 'Pune Swargate → Satara',
      dateLabel: 'Past (sample)',
      passenger: 'Demo Passenger',
      status: 'Completed (demo)',
      seats: '1 seat (sample)',
      note: 'Demonstration record only — not a valid ticket.',
    ),
  ];

  static const List<String> popularDestinations = [
    'Mumbai Dadar',
    'Pune Swargate',
    'Nashik CBS',
    'Kolhapur CBS',
    'Aurangabad CBS',
    'Nagpur CBS',
  ];
}

class DemoStop {
  const DemoStop({
    required this.id,
    required this.name,
    this.nameMr,
    this.district,
    this.taluka,
    this.type,
    this.latitude,
    this.longitude,
    this.coordinateStatus = 'not_recorded',
    this.routes = const [],
  });
  final String id;
  final String name;
  final String? nameMr;
  final String? district;
  final String? taluka;
  final String? type;
  final double? latitude;
  final double? longitude;
  final String coordinateStatus;
  final List<String> routes;

  String get display => name;
  String get subtitle => [district, type].whereType<String>().join(' • ');
}

class DemoRoute {
  const DemoRoute({
    required this.id,
    required this.name,
    required this.origin,
    required this.destination,
    this.originDistrict,
    this.destinationDistrict,
    this.type,
    this.distanceKm,
    this.estimatedDuration,
    this.stops = const [],
    this.serviceCategory,
  });
  final String id;
  final String name;
  final String origin;
  final String destination;
  final String? originDistrict;
  final String? destinationDistrict;
  final String? type;
  final double? distanceKm;
  final String? estimatedDuration;
  final List<String> stops;
  final String? serviceCategory;
}

class DemoNotification {
  const DemoNotification({
    required this.id,
    required this.title,
    required this.message,
    required this.timeLabel,
    required this.kind,
    this.unread = false,
  });
  final String id;
  final String title;
  final String message;
  final String timeLabel;
  final String kind;
  final bool unread;
}

class DemoTicket {
  const DemoTicket({
    required this.id,
    required this.route,
    required this.dateLabel,
    required this.passenger,
    required this.status,
    required this.seats,
    required this.note,
  });
  final String id;
  final String route;
  final String dateLabel;
  final String passenger;
  final String status;
  final String seats;
  final String note;
}
