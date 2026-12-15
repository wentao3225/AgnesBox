import { useEffect, useState } from 'react';
import { Button } from 'antd';
import { ReloadOutlined } from '@ant-design/icons';
import { suggestionsAPI } from '../services/api';

// 灵感建议：从后端随机取 5 条，点击填入描述框，可「换一批」
const SuggestionPanel = ({ type, onPick }) => {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(false);

  const fetchItems = async () => {
    setLoading(true);
    try {
      const res = await suggestionsAPI.get(type);
      setItems(res.items || []);
    } catch {
      setItems([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchItems();
  }, [type]);

  if (!items.length) return null;

  return (
    <div className="suggestion-panel">
      <div className="suggestion-header">
        <span>灵感建议</span>
        <Button size="small" icon={<ReloadOutlined />} onClick={fetchItems} loading={loading}>
          换一批
        </Button>
      </div>
      <ul>
        {items.map((text, index) => (
          <li key={index}>
            <button type="button" onClick={() => onPick(text)}>
              {text}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
};

export default SuggestionPanel;
