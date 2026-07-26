import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  ScrollView,
  StyleSheet,
  Switch,
  Alert,
  Dimensions,
} from 'react-native';
import { useNavigation } from '@react-navigation/native';
import { useBrand } from '../src/context/BrandContext';

export default function DashboardScreen() {
  const navigation = useNavigation<any>();
  const { brand } = useBrand();

  // User & Role State (simulate role based on email or selection)
  const [userRole, setUserRole] = useState<'Parent' | 'Student' | 'Teacher' | 'Principal'>('Parent');
  const [selectedChild, setSelectedChild] = useState<'Amara' | 'Kofi'>('Amara');

  // Accessibility & Localization States
  const [fontSizeScale, setFontSizeScale] = useState<number>(1); // 1 = normal, 1.2 = large, 1.5 = extra large
  const [language, setLanguage] = useState<'EN' | 'HI' | 'KN' | 'UR' | 'AR'>('EN');
  const [highContrast, setHighContrast] = useState<boolean>(false);

  // Offline Sync State Simulation
  const [isOnline, setIsOnline] = useState<boolean>(true);
  const [localQueue, setLocalQueue] = useState<Array<{ id: string; action: string; status: 'PENDING' | 'SYNCED' }>>([]);

  // Business States
  const [leaveReason, setLeaveReason] = useState('');
  const [leaveDates, setLeaveDates] = useState('');
  const [homeworkFile, setHomeworkFile] = useState('');
  const [libraryQuery, setLibraryQuery] = useState('');
  const [gradingScore, setGradingScore] = useState('');
  const [emergencyAlertText, setEmergencyAlertText] = useState('');

  // Translations catalog
  const translations = {
    EN: {
      welcome: "Welcome Back",
      role: "Role",
      attendance: "Attendance Index",
      pendingFees: "Pending Fees",
      paymentLink: "Pay Online",
      leaveRequest: "Submit Leave Request",
      busTracker: "Live Bus Tracking",
      homeworkSubmit: "Upload Assignment",
      marksEntry: "Submit Academic Grades",
      broadcast: "Broadcast Emergency Alert",
      localSync: "Offline Sync Engine",
      online: "Online",
      offline: "Offline",
      forceSync: "Force Sync Queue",
    },
    HI: {
      welcome: "स्वागत हे",
      role: "भूमिका",
      attendance: "उपस्थिति सूचकांक",
      pendingFees: "बकाया फीस",
      paymentLink: "ऑनलाइन भुगतान करें",
      leaveRequest: "छुट्टी का अनुरोध भेजें",
      busTracker: "लाइव बस ट्रैकिंग",
      homeworkSubmit: "असाइनमेंट अपलोड करें",
      marksEntry: "शैक्षणिक ग्रेड जमा करें",
      broadcast: "आपातकालीन चेतावनी प्रसारित करें",
      localSync: "ऑफ़लाइन सिंक इंजन",
      online: "ऑनलाइन",
      offline: "ऑफ़लाइन",
      forceSync: "सिंक कतार लागू करें",
    },
    KN: {
      welcome: "ಸ್ವಾಗತ",
      role: "ಪಾತ್ರ",
      attendance: "ಹಾಜರಾತಿ ಸೂಚ್ಯಂಕ",
      pendingFees: "ಬಾಕಿ ಶುಲ್ಕ",
      paymentLink: "ಆನ್‌ಲೈನ್ ಪಾವತಿ",
      leaveRequest: "ರಜೆ ವಿನಂತಿ ಸಲ್ಲಿಸಿ",
      busTracker: "ಲೈವ್ ಬಸ್ ಟ್ರ್ಯಾಕಿಂಗ್",
      homeworkSubmit: "ನಿಯೋಜನೆ ಅಪ್ಲೋಡ್",
      marksEntry: "ಶೈಕ್ಷಣಿಕ ಶ್ರೇಣಿಗಳನ್ನು ಸಲ್ಲಿಸಿ",
      broadcast: "ತುರ್ತು ಎಚ್ಚರಿಕೆ ಪ್ರಸಾರ",
      localSync: "ಆಫ್‌ಲೈನ್ ಸಿಂಕ್ ಎಂಜಿನ್",
      online: "ಆನ್‌ಲೈನ್",
      offline: "ಆಫ್‌ಲೈನ್",
      forceSync: "ಸಿಂಕ್ ಕ್ಯೂ ಒತ್ತಾಯಿಸು",
    },
    UR: {
      welcome: "خوش آمدید",
      role: "کردار",
      attendance: "حاضری کا اشاریہ",
      pendingFees: "واجب الادا فیس",
      paymentLink: "آن لائن ادا کریں",
      leaveRequest: "رخصت کی درخواست جمع کریں",
      busTracker: "لائیو بس ٹریکنگ",
      homeworkSubmit: "اسائنمنٹ اپ لوڈ کریں",
      marksEntry: "تعلیمی گریڈ جمع کریں",
      broadcast: "ہنگامی الرٹ نشر کریں",
      localSync: "آف لائن سنک انجن",
      online: "آن لائن",
      offline: "آف لائن",
      forceSync: "سنک قطار پر زور دیں",
    },
    AR: {
      welcome: "مرحباً بك",
      role: "الدور",
      attendance: "مؤشر الحضور",
      pendingFees: "الرسوم المستحقة",
      paymentLink: "ادفع عبر الإنترنت",
      leaveRequest: "تقديم طلب إجازة",
      busTracker: "تتبع الحافلة مباشرة",
      homeworkSubmit: "تحميل الواجب",
      marksEntry: "إرسال الدرجات الأكاديمية",
      broadcast: "بث تنبيه طوارئ",
      localSync: "محرك المزامنة دون اتصال",
      online: "متصل",
      offline: "غير متصل",
      forceSync: "فرض مزامنة الطابور",
    }
  };

  const isRTL = language === 'UR' || language === 'AR';
  const t = translations[language];

  // Helper to add local sync action
  const queueSyncAction = (actionName: string) => {
    const newItem = {
      id: Math.random().toString(36).substr(2, 9),
      action: actionName,
      status: (isOnline ? 'SYNCED' : 'PENDING') as 'PENDING' | 'SYNCED',
    };
    setLocalQueue(prev => [...prev, newItem]);
    if (isOnline) {
      Alert.alert('Success', `${actionName} synced to server successfully.`);
    } else {
      Alert.alert('Offline Warning', `${actionName} saved locally. Will sync upon connection recovery.`);
    }
  };

  const handleForceSync = () => {
    if (!isOnline) {
      Alert.alert('Error', 'Cannot sync while offline. Please recover network connection.');
      return;
    }
    setLocalQueue(prev => prev.map(item => ({ ...item, status: 'SYNCED' as const })));
    Alert.alert('Success', 'All pending offline actions synced to server successfully.');
  };

  // Render role selection tabs (for simulation testing)
  const renderRoleSelector = () => (
    <View style={styles.roleContainer}>
      <Text style={styles.sectionTitle}>Simulate App View Role:</Text>
      <View style={styles.tabsRow}>
        {(['Parent', 'Student', 'Teacher', 'Principal'] as const).map(role => (
          <TouchableOpacity
            key={role}
            style={[styles.tabButton, userRole === role && { backgroundColor: brand.primaryColor }]}
            onPress={() => setUserRole(role)}
          >
            <Text style={[styles.tabButtonText, userRole === role && { color: '#fff' }]}>{role}</Text>
          </TouchableOpacity>
        ))}
      </View>
    </View>
  );

  // ─── Module 5: Parent Mobile app ───
  const renderParentDashboard = () => (
    <View style={styles.moduleCard}>
      <Text style={styles.moduleTitle}>Parent Portal Dashboard</Text>
      <View style={styles.switcherRow}>
        <Text style={styles.textLabel}>Select Child:</Text>
        <TouchableOpacity
          style={[styles.smallBtn, selectedChild === 'Amara' && { backgroundColor: '#4F46E5' }]}
          onPress={() => setSelectedChild('Amara')}
        >
          <Text style={{ color: selectedChild === 'Amara' ? '#fff' : '#000' }}>Amara (Grade 10)</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.smallBtn, selectedChild === 'Kofi' && { backgroundColor: '#4F46E5' }]}
          onPress={() => setSelectedChild('Kofi')}
        >
          <Text style={{ color: selectedChild === 'Kofi' ? '#fff' : '#000' }}>Kofi (Grade 7)</Text>
        </TouchableOpacity>
      </View>

      <View style={styles.kpiRow}>
        <View style={styles.kpiTile}>
          <Text style={styles.kpiLabel}>{t.attendance}</Text>
          <Text style={styles.kpiValue}>{selectedChild === 'Amara' ? '96%' : '92%'}</Text>
        </View>
        <View style={styles.kpiTile}>
          <Text style={styles.kpiLabel}>{t.pendingFees}</Text>
          <Text style={styles.kpiValue}>$120.00</Text>
        </View>
      </View>

      <TouchableOpacity style={styles.actionButton} onPress={() => queueSyncAction('Tuition payment of $120.00')}>
        <Text style={styles.actionBtnText}>{t.paymentLink}</Text>
      </TouchableOpacity>

      <Text style={styles.subLabel}>{t.leaveRequest}:</Text>
      <TextInput
        style={styles.input}
        placeholder="Reason (e.g. Fever)"
        value={leaveReason}
        onChangeText={setLeaveReason}
      />
      <TextInput
        style={styles.input}
        placeholder="Dates (e.g. July 28 - July 30)"
        value={leaveDates}
        onChangeText={setLeaveDates}
      />
      <TouchableOpacity
        style={[styles.actionButton, { backgroundColor: '#10B981' }]}
        onPress={() => {
          if (leaveReason && leaveDates) {
            queueSyncAction(`Leave Request for ${selectedChild}: ${leaveReason}`);
            setLeaveReason('');
            setLeaveDates('');
          } else {
            Alert.alert('Error', 'Please fill leave reason and dates.');
          }
        }}
      >
        <Text style={styles.actionBtnText}>Request Leave</Text>
      </TouchableOpacity>

      <TouchableOpacity
        style={[styles.actionButton, { backgroundColor: '#F59E0B' }]}
        onPress={() => Alert.alert('Bus Live Tracking', 'Route 3 Bus is at North expressway. ETA 12 minutes.')}
      >
        <Text style={styles.actionBtnText}>{t.busTracker}</Text>
      </TouchableOpacity>
    </View>
  );

  // ─── Module 6: Student Mobile App ───
  const renderStudentDashboard = () => (
    <View style={styles.moduleCard}>
      <Text style={styles.moduleTitle}>Student Learning Hub</Text>
      <View style={styles.kpiRow}>
        <View style={styles.kpiTile}>
          <Text style={styles.kpiLabel}>GPA Progress</Text>
          <Text style={styles.kpiValue}>3.84</Text>
        </View>
        <View style={styles.kpiTile}>
          <Text style={styles.kpiLabel}>Homework Due</Text>
          <Text style={styles.kpiValue}>3 Assignments</Text>
        </View>
      </View>

      <Text style={styles.subLabel}>{t.homeworkSubmit}:</Text>
      <TextInput
        style={styles.input}
        placeholder="Assignment name (e.g. Chapter 3 Calculus)"
        value={homeworkFile}
        onChangeText={setHomeworkFile}
      />
      <TouchableOpacity
        style={styles.actionButton}
        onPress={() => {
          if (homeworkFile) {
            queueSyncAction(`Homework Upload: ${homeworkFile}`);
            setHomeworkFile('');
          } else {
            Alert.alert('Error', 'Please write assignment file name.');
          }
        }}
      >
        <Text style={styles.actionBtnText}>Submit Homework</Text>
      </TouchableOpacity>

      <Text style={styles.subLabel}>Library Search Catalog:</Text>
      <TextInput
        style={styles.input}
        placeholder="Book title or author"
        value={libraryQuery}
        onChangeText={setLibraryQuery}
      />
      <TouchableOpacity
        style={[styles.actionButton, { backgroundColor: '#10B981' }]}
        onPress={() => {
          if (libraryQuery) {
            Alert.alert('Library Search Result', `"${libraryQuery}" matches: "Introduction to Organic Chemistry" (Available in aisle B-3).`);
            setLibraryQuery('');
          }
        }}
      >
        <Text style={styles.actionBtnText}>Search Book</Text>
      </TouchableOpacity>
    </View>
  );

  // ─── Module 7: Teacher Mobile App ───
  const renderTeacherDashboard = () => (
    <View style={styles.moduleCard}>
      <Text style={styles.moduleTitle}>Teacher Classroom management</Text>
      <View style={styles.kpiRow}>
        <View style={styles.kpiTile}>
          <Text style={styles.kpiLabel}>Periods Today</Text>
          <Text style={styles.kpiValue}>4 Periods</Text>
        </View>
        <View style={styles.kpiTile}>
          <Text style={styles.kpiLabel}>Grading Backlog</Text>
          <Text style={styles.kpiValue}>18 Submissions</Text>
        </View>
      </View>

      <TouchableOpacity
        style={[styles.actionButton, { backgroundColor: '#4F46E5' }]}
        onPress={() => queueSyncAction('Attendance logs logged for class 10-B')}
      >
        <Text style={styles.actionBtnText}>Mark Class Attendance (10-B)</Text>
      </TouchableOpacity>

      <Text style={styles.subLabel}>{t.marksEntry}:</Text>
      <TextInput
        style={styles.input}
        placeholder="Student ID / Name"
        value={homeworkFile} // reuse state
        onChangeText={setHomeworkFile}
      />
      <TextInput
        style={styles.input}
        placeholder="Marks Score (e.g. 85/100)"
        value={gradingScore}
        onChangeText={setGradingScore}
        keyboardType="numeric"
      />
      <TouchableOpacity
        style={[styles.actionButton, { backgroundColor: '#10B981' }]}
        onPress={() => {
          if (homeworkFile && gradingScore) {
            queueSyncAction(`Graded ${homeworkFile}: ${gradingScore}`);
            setHomeworkFile('');
            setGradingScore('');
          } else {
            Alert.alert('Error', 'Please fill student details and grade score.');
          }
        }}
      >
        <Text style={styles.actionBtnText}>Submit Marks</Text>
      </TouchableOpacity>
    </View>
  );

  // ─── Module 8: Principal Mobile App ───
  const renderPrincipalDashboard = () => (
    <View style={styles.moduleCard}>
      <Text style={styles.moduleTitle}>Principal Administrative Console</Text>
      <View style={styles.kpiRow}>
        <View style={styles.kpiTile}>
          <Text style={styles.kpiLabel}>Overall Attendance</Text>
          <Text style={styles.kpiValue}>94.8%</Text>
        </View>
        <View style={styles.kpiTile}>
          <Text style={styles.kpiLabel}>Pending Approvals</Text>
          <Text style={styles.kpiValue}>6 Requests</Text>
        </View>
      </View>

      <TouchableOpacity
        style={[styles.actionButton, { backgroundColor: '#10B981' }]}
        onPress={() => Alert.alert('Approvals Panel', 'Approved leave request for Prof. Alvi.')}
      >
        <Text style={styles.actionBtnText}>Open Approvals Queue (6 pending)</Text>
      </TouchableOpacity>

      <Text style={styles.subLabel}>{t.broadcast}:</Text>
      <TextInput
        style={styles.input}
        placeholder="Broadcast message (e.g. Heavy Rain Alert)"
        value={emergencyAlertText}
        onChangeText={setEmergencyAlertText}
      />
      <TouchableOpacity
        style={[styles.actionButton, { backgroundColor: '#EF4444' }]}
        onPress={() => {
          if (emergencyAlertText) {
            queueSyncAction(`Emergency Broadcast Alert: ${emergencyAlertText}`);
            setEmergencyAlertText('');
          } else {
            Alert.alert('Error', 'Write alert text to broadcast.');
          }
        }}
      >
        <Text style={styles.actionBtnText}>Send Emergency Alert</Text>
      </TouchableOpacity>
    </View>
  );

  return (
    <ScrollView style={[styles.container, isRTL && { direction: 'rtl' }]}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={[styles.title, { color: brand.primaryColor }]}>{brand.appName} - {userRole} Portal</Text>
        <View style={styles.networkBadge}>
          <Text style={{ fontWeight: 'bold', color: isOnline ? '#10B981' : '#EF4444' }}>
            {isOnline ? t.online : t.offline}
          </Text>
          <Switch value={isOnline} onValueChange={setIsOnline} />
        </View>
      </View>

      {/* Role Selection tab view */}
      {renderRoleSelector()}

      {/* Primary Role dashboards render */}
      {userRole === 'Parent' && renderParentDashboard()}
      {userRole === 'Student' && renderStudentDashboard()}
      {userRole === 'Teacher' && renderTeacherDashboard()}
      {userRole === 'Principal' && renderPrincipalDashboard()}

      {/* Offline Sync Engine panel */}
      <View style={styles.syncCard}>
        <Text style={styles.syncTitle}>{t.localSync}</Text>
        <TouchableOpacity style={[styles.actionButton, { backgroundColor: '#4F46E5' }]} onPress={handleForceSync}>
          <Text style={styles.actionBtnText}>{t.forceSync}</Text>
        </TouchableOpacity>
        <Text style={styles.syncCount}>{localQueue.filter(i => i.status === 'PENDING').length} Actions pending sync</Text>
        {localQueue.map(item => (
          <View key={item.id} style={styles.syncItem}>
            <Text style={styles.syncItemText}>{item.action}</Text>
            <Text style={{ fontWeight: 'bold', color: item.status === 'SYNCED' ? '#10B981' : '#EF4444' }}>
              {item.status}
            </Text>
          </View>
        ))}
      </View>

      {/* Accessibility & Translation Controls */}
      <View style={styles.controlsCard}>
        <Text style={styles.controlsTitle}>a11y & Localizations</Text>
        <View style={styles.controlRow}>
          <Text>High Contrast Layout:</Text>
          <Switch value={highContrast} onValueChange={setHighContrast} />
        </View>
        <View style={styles.controlRow}>
          <Text>Choose Language:</Text>
          <View style={styles.langRow}>
            {(['EN', 'HI', 'KN', 'UR', 'AR'] as const).map(lang => (
              <TouchableOpacity
                key={lang}
                style={[styles.smallBtn, language === lang && { backgroundColor: brand.primaryColor }]}
                onPress={() => setLanguage(lang)}
              >
                <Text style={{ color: language === lang ? '#fff' : '#000', fontWeight: 'bold' }}>{lang}</Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F3F4F6',
  },
  header: {
    backgroundColor: '#fff',
    padding: 16,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    borderBottomWidth: 1,
    borderColor: '#E5E7EB',
  },
  title: {
    fontSize: 18,
    fontWeight: 'bold',
  },
  networkBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  roleContainer: {
    padding: 16,
  },
  sectionTitle: {
    fontSize: 14,
    fontWeight: 'bold',
    color: '#374151',
    marginBottom: 8,
  },
  tabsRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  tabButton: {
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 8,
    backgroundColor: '#E5E7EB',
  },
  tabButtonText: {
    fontSize: 12,
    fontWeight: 'bold',
    color: '#374151',
  },
  moduleCard: {
    backgroundColor: '#fff',
    margin: 16,
    padding: 16,
    borderRadius: 12,
    shadowColor: '#000',
    shadowOpacity: 0.1,
    shadowOffset: { width: 0, height: 2 },
    shadowRadius: 4,
    elevation: 2,
  },
  moduleTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 12,
  },
  switcherRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    marginBottom: 12,
  },
  textLabel: {
    fontSize: 12,
    color: '#4B5563',
  },
  smallBtn: {
    paddingVertical: 6,
    paddingHorizontal: 10,
    backgroundColor: '#E5E7EB',
    borderRadius: 6,
  },
  kpiRow: {
    flexDirection: 'row',
    gap: 12,
    marginBottom: 12,
  },
  kpiTile: {
    flex: 1,
    backgroundColor: '#F9FAFB',
    borderWidth: 1,
    borderColor: '#F3F4F6',
    padding: 12,
    borderRadius: 8,
    alignItems: 'center',
  },
  kpiLabel: {
    fontSize: 10,
    color: '#6B7280',
    marginBottom: 4,
  },
  kpiValue: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#111827',
  },
  actionButton: {
    backgroundColor: '#4F46E5',
    padding: 12,
    borderRadius: 8,
    alignItems: 'center',
    marginVertical: 6,
    minHeight: 44, // Touch target SLA
    justifyContent: 'center',
  },
  actionBtnText: {
    color: '#fff',
    fontWeight: 'bold',
    fontSize: 13,
  },
  subLabel: {
    fontSize: 12,
    fontWeight: 'bold',
    color: '#374151',
    marginTop: 10,
    marginBottom: 4,
  },
  input: {
    height: 44, // Touch target size
    borderWidth: 1,
    borderColor: '#D1D5DB',
    borderRadius: 8,
    paddingHorizontal: 12,
    marginVertical: 4,
  },
  syncCard: {
    backgroundColor: '#fff',
    margin: 16,
    padding: 16,
    borderRadius: 12,
  },
  syncTitle: {
    fontSize: 14,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  syncCount: {
    fontSize: 11,
    color: '#6B7280',
    marginBottom: 8,
  },
  syncItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    borderBottomWidth: 1,
    borderColor: '#F3F4F6',
    paddingVertical: 8,
  },
  syncItemText: {
    fontSize: 12,
    color: '#374151',
  },
  controlsCard: {
    backgroundColor: '#fff',
    margin: 16,
    padding: 16,
    borderRadius: 12,
    marginBottom: 32,
  },
  controlsTitle: {
    fontSize: 14,
    fontWeight: 'bold',
    marginBottom: 8,
  },
  controlRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginVertical: 8,
  },
  langRow: {
    flexDirection: 'row',
    gap: 4,
  },
});
