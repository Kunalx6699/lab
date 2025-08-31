import java.util.*; 
class gen{
public static void main(String args[]){ 

ArrayList<String> list=new ArrayList<String>(); 
list.add("Kunal");
list.add("Sharma");
//list.add(32);//compile time error

String s=list.get(1);//type casting is not required 
System.out.println("element is: "+s);

Iterator<String> itr=list.iterator(); while(itr.hasNext()){ System.out.println(itr.next());
}
}
}
