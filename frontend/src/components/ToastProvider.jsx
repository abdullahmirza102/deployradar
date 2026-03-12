import { createContext, useContext, useMemo, useState } from 'react'

const ToastContext = createContext({ addToast: () => {} })

export function useToasts() {
  return useContext(ToastContext)
}

export function ToastProvider({ children }) {
  const [items, setItems] = useState([])

  const addToast = (message) => {
    const id = Date.now() + Math.random()
    setItems((prev) => [...prev, { id, message }])
    setTimeout(() => {
      setItems((prev) => prev.filter((item) => item.id !== id))
    }, 4000)
  }

  const value = useMemo(() => ({ addToast }), [])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="fixed bottom-4 right-4 z-50 flex w-80 flex-col gap-2">
        {items.map((item) => (
          <div key={item.id} className="card animate-slideUp px-3 py-2 text-sm shadow-glow">
            {item.message}
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}
