package com.pilot.applet;

import com.pilot.json.Json;

import javax.swing.BorderFactory;
import javax.swing.JApplet;
import javax.swing.JButton;
import javax.swing.JCheckBox;
import javax.swing.JComboBox;
import javax.swing.JLabel;
import javax.swing.JOptionPane;
import javax.swing.JPanel;
import javax.swing.JScrollPane;
import javax.swing.JTabbedPane;
import javax.swing.JTable;
import javax.swing.JTextArea;
import javax.swing.JTextField;
import javax.swing.SwingUtilities;
import javax.swing.table.DefaultTableModel;
import java.awt.BorderLayout;
import java.awt.FlowLayout;
import java.awt.GridLayout;
import java.util.List;
import java.util.Map;

/**
 * Legacy Java applet UI for the membership portal.
 * Talks to the JSON backend at {@code /api}; the HTML host page also fetches
 * those endpoints so the discovery harness can capture network traffic.
 */
public class PilotApplet extends JApplet {
    private ApiClient api;
    private final DefaultTableModel membersModel = model("ID", "Name", "Email", "Status");
    private final DefaultTableModel membershipsModel = model("ID", "Member", "Plan", "Status");
    private final DefaultTableModel classesModel = model("ID", "Title", "Starts", "Status");
    private final DefaultTableModel notificationsModel = model("ID", "Subject", "Member", "Status");
    private final JLabel status = new JLabel("Ready");
    private JTextField searchField;

    @Override
    public void init() {
        String base = getDocumentBase() == null ? "http://localhost:8080/" : getDocumentBase().toString();
        api = new ApiClient(base, getParameter("backendUrl"), getParameter("sessionToken"));
        SwingUtilities.invokeLater(this::buildUi);
    }

    @Override
    public void start() {
        SwingUtilities.invokeLater(this::reloadAll);
    }

    private void buildUi() {
        JTabbedPane tabs = new JTabbedPane();
        tabs.addTab("Members", membersPanel());
        tabs.addTab("Memberships", membershipsPanel());
        tabs.addTab("Classes", classesPanel());
        tabs.addTab("Notifications", tablePanel(notificationsModel));

        JPanel root = new JPanel(new BorderLayout(8, 8));
        root.setBorder(BorderFactory.createEmptyBorder(8, 8, 8, 8));
        root.add(new JLabel("PhD Pilot Java Applet — membership & class management"), BorderLayout.NORTH);
        root.add(tabs, BorderLayout.CENTER);
        root.add(status, BorderLayout.SOUTH);
        setContentPane(root);
        validate();
    }

    private JPanel membersPanel() {
        searchField = new JTextField(18);
        JButton search = new JButton("Search");
        search.addActionListener(e -> loadMembers());
        JButton create = new JButton("New Member");
        create.addActionListener(e -> createMember());
        JPanel top = new JPanel(new FlowLayout(FlowLayout.LEFT));
        top.add(new JLabel("Search"));
        top.add(searchField);
        top.add(search);
        top.add(create);
        JPanel panel = new JPanel(new BorderLayout());
        panel.add(top, BorderLayout.NORTH);
        panel.add(new JScrollPane(new JTable(membersModel)), BorderLayout.CENTER);
        return panel;
    }

    private JPanel membershipsPanel() {
        JTable table = new JTable(membershipsModel);
        JButton suspend = new JButton("Suspend");
        suspend.addActionListener(e -> membershipAction(table, "suspend"));
        JButton reactivate = new JButton("Reactivate");
        reactivate.addActionListener(e -> membershipAction(table, "reactivate"));
        JButton cancel = new JButton("Cancel");
        cancel.addActionListener(e -> membershipAction(table, "cancel"));
        JPanel buttons = new JPanel(new FlowLayout(FlowLayout.LEFT));
        buttons.add(suspend);
        buttons.add(reactivate);
        buttons.add(cancel);
        JPanel panel = new JPanel(new BorderLayout());
        panel.add(buttons, BorderLayout.NORTH);
        panel.add(new JScrollPane(table), BorderLayout.CENTER);
        return panel;
    }

    private JPanel classesPanel() {
        JTable table = new JTable(classesModel);
        JButton cancel = new JButton("Cancel class");
        cancel.addActionListener(e -> cancelClass(table));
        JPanel buttons = new JPanel(new FlowLayout(FlowLayout.LEFT));
        buttons.add(cancel);
        JPanel panel = new JPanel(new BorderLayout());
        panel.add(buttons, BorderLayout.NORTH);
        panel.add(new JScrollPane(table), BorderLayout.CENTER);
        return panel;
    }

    private JPanel tablePanel(DefaultTableModel model) {
        JPanel panel = new JPanel(new BorderLayout());
        panel.add(new JScrollPane(new JTable(model)), BorderLayout.CENTER);
        return panel;
    }

    private void reloadAll() {
        loadMembers();
        loadList("/memberships", "memberships", membershipsModel,
            new String[]{"id", "member_name", "plan_name", "status"});
        loadList("/class_sessions", "class_sessions", classesModel,
            new String[]{"id", "title", "starts_at", "status"});
        loadList("/notification_logs", "notification_logs", notificationsModel,
            new String[]{"id", "subject", "member_name", "status"});
    }

    private void loadMembers() {
        String q = searchField == null ? "" : searchField.getText().trim();
        String path = q.isEmpty() ? "/members" : "/members?q=" + q;
        loadList(path, "members", membersModel, new String[]{"id", "name", "email", "status"});
    }

    @SuppressWarnings("unchecked")
    private void loadList(String path, String key, DefaultTableModel model, String[] fields) {
        Map<String, Object> response = api.get(path);
        if (response.get("error") != null) {
            status.setText(String.valueOf(response.get("error")));
            return;
        }
        Object raw = response.get(key);
        model.setRowCount(0);
        if (raw instanceof List) {
            for (Object item : (List<Object>) raw) {
                if (!(item instanceof Map)) {
                    continue;
                }
                Map<String, Object> row = (Map<String, Object>) item;
                Object[] values = new Object[fields.length];
                for (int i = 0; i < fields.length; i++) {
                    values[i] = row.get(fields[i]);
                }
                model.addRow(values);
            }
        }
        status.setText("Loaded " + key.replace('_', ' '));
    }

    private void createMember() {
        JTextField first = new JTextField();
        JTextField last = new JTextField();
        JTextField email = new JTextField();
        JTextField phone = new JTextField();
        JPanel form = new JPanel(new GridLayout(0, 1));
        form.add(new JLabel("First name"));
        form.add(first);
        form.add(new JLabel("Last name"));
        form.add(last);
        form.add(new JLabel("Email"));
        form.add(email);
        form.add(new JLabel("Phone"));
        form.add(phone);
        int option = JOptionPane.showConfirmDialog(this, form, "New Member", JOptionPane.OK_CANCEL_OPTION);
        if (option != JOptionPane.OK_OPTION) {
            return;
        }
        Map<String, Object> result = api.post("/members", Json.map(
            "first_name", first.getText(),
            "last_name", last.getText(),
            "email", email.getText(),
            "phone", phone.getText(),
            "status", "active"));
        status.setText(result.get("error") == null ? "Member created" : String.valueOf(result.get("error")));
        loadMembers();
    }

    private void membershipAction(JTable table, String action) {
        int row = table.getSelectedRow();
        if (row < 0) {
            JOptionPane.showMessageDialog(this, "Select a membership first.");
            return;
        }
        Object id = membershipsModel.getValueAt(row, 0);
        Map<String, Object> body = Json.map();
        if ("suspend".equals(action)) {
            String reason = JOptionPane.showInputDialog(this, "Suspension reason");
            if (reason == null || reason.trim().isEmpty()) {
                return;
            }
            body.put("reason", reason);
        }
        Map<String, Object> result = api.post("/memberships/" + id + "/" + action, body);
        status.setText(result.get("error") == null ? "Membership " + action : String.valueOf(result.get("error")));
        reloadAll();
    }

    private void cancelClass(JTable table) {
        int row = table.getSelectedRow();
        if (row < 0) {
            JOptionPane.showMessageDialog(this, "Select a class first.");
            return;
        }
        Object id = classesModel.getValueAt(row, 0);
        JTextArea reason = new JTextArea(3, 20);
        JCheckBox notify = new JCheckBox("Notify enrolled members?");
        JPanel form = new JPanel(new GridLayout(0, 1));
        form.add(new JLabel("Cancellation reason"));
        form.add(reason);
        form.add(notify);
        int option = JOptionPane.showConfirmDialog(this, form, "Cancel Class", JOptionPane.OK_CANCEL_OPTION);
        if (option != JOptionPane.OK_OPTION) {
            return;
        }
        Map<String, Object> result = api.post("/class_sessions/" + id + "/cancel", Json.map(
            "cancellation_reason", reason.getText(),
            "notify_members", Boolean.valueOf(notify.isSelected())));
        status.setText(result.get("error") == null ? "Class cancelled" : String.valueOf(result.get("error")));
        reloadAll();
    }

    private static DefaultTableModel model(String... columns) {
        return new DefaultTableModel(columns, 0) {
            @Override
            public boolean isCellEditable(int row, int column) {
                return false;
            }
        };
    }
}
